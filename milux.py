import fcntl
import importlib.util
import json
import os
import signal
import struct
import subprocess
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = 8080
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_ROOT = os.path.join(BASE_DIR, "ui")
APPS_DIR = os.path.join(BASE_DIR, "app")

running_apps = {}
app_modes = {}
_uinput_lock = threading.Lock()

# Costanti Linux input per KEY_F11
EV_SYN = 0x00
EV_KEY = 0x01
SYN_REPORT = 0x00
KEY_A = 30
KEY_F11 = 87

UI_SET_EVBIT = 0x40045564
UI_SET_KEYBIT = 0x40045565
UI_DEV_CREATE = 0x5501
UI_DEV_DESTROY = 0x5502
UI_DEV_SETUP = 0x405c5503


def log(msg):
    print(msg, flush=True)


def send_f11():
    with _uinput_lock:
        try:
            fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
        except OSError as e:
            log(f"[MILUX] Impossibile aprire /dev/uinput: {e}")
            return

        try:
            fcntl.ioctl(fd, UI_SET_EVBIT, EV_KEY)
            fcntl.ioctl(fd, UI_SET_EVBIT, EV_SYN)
            fcntl.ioctl(fd, UI_SET_KEYBIT, KEY_A)
            fcntl.ioctl(fd, UI_SET_KEYBIT, KEY_F11)

            setup = struct.pack("HHHH80sI", 0x03, 0x1234, 0x5678, 1, b"milux-f11", 0)
            fcntl.ioctl(fd, UI_DEV_SETUP, setup)
            fcntl.ioctl(fd, UI_DEV_CREATE)
            time.sleep(0.25)

            now = time.time()
            sec, usec = int(now), int((now - int(now)) * 1_000_000)
            for val in (1, 0):
                ev = struct.pack("llHHi", sec, usec, EV_KEY, KEY_F11, val)
                syn = struct.pack("llHHi", sec, usec, EV_SYN, SYN_REPORT, 0)
                os.write(fd, ev + syn)
                time.sleep(0.05)

            time.sleep(0.25)
            fcntl.ioctl(fd, UI_DEV_DESTROY)
        except Exception as e:
            log(f"[MILUX] Errore invio F11 via uinput: {e}")
        finally:
            os.close(fd)


def trigger_fullscreen_async(delay=1.2):
    def _worker():
        time.sleep(delay)
        send_f11()

    threading.Thread(target=_worker, daemon=True).start()


def get_wayland_env():
    env = os.environ.copy()
    env["WAYLAND_DISPLAY"] = os.environ.get("WAYLAND_DISPLAY", "wayland-1")
    env["XDG_RUNTIME_DIR"] = os.environ.get("XDG_RUNTIME_DIR", "/run/user/0")
    env["XDG_CONFIG_HOME"] = os.environ.get("XDG_CONFIG_HOME", "/root/.config")
    env["LD_LIBRARY_PATH"] = "/app/lib:/app/lib/aarch64-linux-gnu"
    env["COG_MODULEDIR"] = "/app/lib/cog/modules"
    env["EGL_PLATFORM"] = "wayland"
    env["WEBKIT_EGL_API"] = "gles2"
    for var in ("MESA_LOADER_DRIVER_OVERRIDE", "GALLIUM_DRIVER", "MESA_VK_IGNORE_DEVICES"):
        env.pop(var, None)
    return env


def cleanup_dead_processes():
    dead = [app_id for app_id, proc in running_apps.items() if proc.poll() is not None]
    for app_id in dead:
        proc = running_apps.pop(app_id)
        log(f"[MILUX] Processo {app_id} (PID {proc.pid}) terminato con codice {proc.returncode}")


def load_app_api(app_id):
    if not app_id or "/" in app_id or "\\" in app_id or app_id.startswith("."):
        return None
    app_api_path = os.path.join(APPS_DIR, app_id, "api.py")
    if not os.path.isfile(app_api_path):
        return None
    spec = importlib.util.spec_from_file_location(f"milux_app_{app_id}_api", app_api_path)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def get_available_apps():
    apps = []
    app_modes.clear()

    if os.path.exists(APPS_DIR):
        for name in sorted(os.listdir(APPS_DIR)):
            app_path = os.path.join(APPS_DIR, name)
            if os.path.isdir(app_path) and os.path.exists(os.path.join(app_path, "index.html")):
                app_info = {
                    "id": name,
                    "title": name.upper(),
                    "description": "",
                    "icon": None,
                    "icon_behavior": "static",
                    "mode": "windowed",
                    "running": name in running_apps,
                    "pid": running_apps[name].pid if name in running_apps else None,
                }

                manifest_path = os.path.join(app_path, "manifest.json")
                if os.path.exists(manifest_path):
                    try:
                        with open(manifest_path, "r", encoding="utf-8") as f:
                            manifest = json.load(f)
                            app_info["title"] = manifest.get("title", app_info["title"])
                            app_info["description"] = manifest.get("description", "")

                            behavior = manifest.get("icon_behavior", "static")
                            if behavior in ("static", "live"):
                                app_info["icon_behavior"] = behavior

                            mode = manifest.get("mode", "windowed")
                            if mode in ("windowed", "fullscreen", "hybrid"):
                                app_info["mode"] = mode

                            icon_val = manifest.get("icon", None)
                            if icon_val:
                                icon_file = os.path.join(app_path, icon_val)
                                if icon_val.startswith(("http://", "https://", "/")):
                                    app_info["icon"] = icon_val
                                elif os.path.isfile(icon_file):
                                    app_info["icon"] = f"/app/{name}/{icon_val}"
                    except Exception as e:
                        log(f"[MILUX] Errore lettura manifest per {name}: {e}")

                app_modes[name] = app_info["mode"]
                apps.append(app_info)
    return apps


class MiluxHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB_ROOT, **kwargs)

    def _send_json(self, data, status=200):
        payload = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _parse_app_api_path(self, path):
        # Supporta:
        #   /app/<app_id>/api
        #   /app/<app_id>/api/stream
        parts = [p for p in path.split("/") if p]
        if len(parts) >= 3 and parts[0] == "app" and parts[2] == "api":
            app_id = parts[1]
            sub = parts[3] if len(parts) >= 4 else ""
            return app_id, sub
        return None, None

    def _stream_ndjson(self, iterator):
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        try:
            for item in iterator:
                if isinstance(item, bytes):
                    chunk = item if item.endswith(b"\n") else item + b"\n"
                elif isinstance(item, str):
                    chunk = (item if item.endswith("\n") else item + "\n").encode("utf-8")
                else:
                    chunk = (json.dumps(item) + "\n").encode("utf-8")
                self.wfile.write(chunk)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        parsed = urlparse(self.path)
        cleanup_dead_processes()

        if parsed.path in ["/api/status", "/api/apps"]:
            apps_list = get_available_apps()
            running_list = [a for a in apps_list if a["running"]]
            self._send_json({
                "status": "ok",
                "running": running_list,
                "apps": apps_list,
            })
            return

        app_id, sub = self._parse_app_api_path(parsed.path)
        if app_id:
            try:
                app_module = load_app_api(app_id)
                if app_module is None:
                    self._send_json({"error": "App API not found"}, status=404)
                    return

                query = parse_qs(parsed.query)
                if sub == "stream" and hasattr(app_module, "stream_get"):
                    self._stream_ndjson(app_module.stream_get(query))
                    return
                if hasattr(app_module, "get_data"):
                    self._send_json(app_module.get_data())
                    return
                if hasattr(app_module, "handle_get"):
                    self._send_json(app_module.handle_get(query))
                    return

                self._send_json({"error": "GET handler not implemented"}, status=404)
            except Exception as e:
                self._send_json({"error": str(e)}, status=500)
            return

        if parsed.path.startswith("/app/"):
            rel_path = parsed.path.lstrip("/")
            target_file = os.path.join(BASE_DIR, rel_path)
            if os.path.exists(target_file) and os.path.isfile(target_file):
                self.directory = BASE_DIR
                try:
                    return super().do_GET()
                finally:
                    self.directory = WEB_ROOT

        self.directory = WEB_ROOT
        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        cleanup_dead_processes()
        get_available_apps()

        content_length = int(self.headers.get("Content-Length", 0))
        body = {}
        if content_length > 0:
            try:
                body = json.loads(self.rfile.read(content_length).decode("utf-8"))
            except json.JSONDecodeError:
                pass

        app_id, sub = self._parse_app_api_path(parsed.path)
        if app_id:
            try:
                app_module = load_app_api(app_id)
                if app_module is None:
                    self._send_json({"error": "App API not found"}, status=404)
                    return

                if sub == "stream" and hasattr(app_module, "stream_post"):
                    self._stream_ndjson(app_module.stream_post(body))
                    return
                if hasattr(app_module, "handle_post"):
                    res = app_module.handle_post(body)
                    if isinstance(res, tuple) and len(res) == 2:
                        self._send_json(res[0], status=res[1])
                    else:
                        self._send_json(res)
                    return

                self._send_json({"error": "POST handler not implemented"}, status=404)
            except Exception as e:
                self._send_json({"error": str(e)}, status=500)
            return

        if not app_id:
            app_id = body.get("app")
        if not app_id and ("/api/kill/" in parsed.path or "/api/launch/" in parsed.path):
            app_id = parsed.path.split("/")[-1]

        if parsed.path == "/api/launch" or parsed.path.startswith("/api/launch/"):
            if not app_id:
                self._send_json({"error": "Missing 'app' parameter"}, status=400)
                return

            if app_id in running_apps:
                self._send_json({"status": "already_running", "app": app_id})
                return

            app_url = f"http://127.0.0.1:{PORT}/app/{app_id}/index.html"
            cog_bin = "/app/bin/cog" if os.path.exists("/app/bin/cog") else "cog"
            mode = app_modes.get(app_id, "windowed")
            log_path = f"/var/log/cog-{app_id}.log"

            try:
                with open(log_path, "w", buffering=1) as cog_log:
                    proc = subprocess.Popen(
                        [
                            cog_bin,
                            "--platform=wl",
                            f"--gapplication-app-id=com.igalia.Cog.{app_id}",
                            app_url,
                        ],
                        env=get_wayland_env(),
                        stdout=cog_log,
                        stderr=subprocess.STDOUT,
                        start_new_session=True,
                    )
                running_apps[app_id] = proc
                log(f"[MILUX] Avviato {app_id} (PID {proc.pid}, mode={mode}), log in {log_path}")
                if mode == "fullscreen":
                    trigger_fullscreen_async(delay=1.2)
                self._send_json({
                    "status": "launched",
                    "app": app_id,
                    "mode": mode,
                    "pid": proc.pid,
                })
            except Exception as e:
                log(f"[MILUX] Errore avvio {app_id}: {e}")
                self._send_json({"error": str(e)}, status=500)
            return

        if parsed.path == "/api/close" or parsed.path.startswith("/api/kill/"):
            if app_id and app_id in running_apps:
                proc = running_apps.pop(app_id)
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                except ProcessLookupError:
                    pass
                log(f"[MILUX] Chiuso {app_id} (PID {proc.pid})")
                self._send_json({"status": "closed", "app": app_id})
            else:
                self._send_json({"status": "not_running", "app": app_id})
            return

        self._send_json({"error": "Not found"}, status=404)

    def log_message(self, format, *args):
        try:
            if args and isinstance(args[0], str) and "/api/status" in args[0]:
                return
        except Exception:
            pass
        log(f"[HTTP] {self.client_address[0]} - - {format % args if args else ''}")


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), MiluxHandler)
    log(f"[MILUX] Server attivo su http://127.0.0.1:{PORT}")

    trigger_fullscreen_async(delay=2.5)
    server.serve_forever()
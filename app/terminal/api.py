import os
import signal
import subprocess
import threading

_ACTIVE = {"proc": None, "lock": threading.Lock()}


def _default_cwd():
    home = os.path.expanduser("~")
    return home if os.path.isdir(home) else "/"


def get_data():
    return {
        "status": "ok",
        "cwd": _default_cwd(),
        "running": _ACTIVE["proc"] is not None and _ACTIVE["proc"].poll() is None,
    }


def handle_post(body):
    data = body or {}
    action = data.get("action")

    if action == "stop":
        with _ACTIVE["lock"]:
            proc = _ACTIVE["proc"]
            if proc is None or proc.poll() is not None:
                return {"stopped": False}
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except ProcessLookupError:
                pass
            return {"stopped": True}

    return {"error": "Azione POST non supportata; usa /app/terminal/api/stream per i comandi"}, 400


def stream_post(body):
    data = body or {}
    cmd = (data.get("cmd") or "").strip()
    cwd = data.get("cwd") or _default_cwd()

    if not cmd:
        yield {"type": "err", "data": "Comando vuoto\n"}
        yield {"type": "exit", "code": 1}
        return

    if not os.path.isdir(cwd):
        cwd = _default_cwd()

    with _ACTIVE["lock"]:
        if _ACTIVE["proc"] is not None and _ACTIVE["proc"].poll() is None:
            yield {"type": "err", "data": "Un comando è già in esecuzione. Fermalo prima.\n"}
            yield {"type": "exit", "code": 1}
            return

        proc = subprocess.Popen(
            cmd,
            shell=True,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            preexec_fn=os.setsid,
        )
        _ACTIVE["proc"] = proc

    try:
        assert proc.stdout is not None
        for line in proc.stdout:
            yield {"type": "out", "data": line}
        rc = proc.wait()
        yield {"type": "exit", "code": rc}
    except Exception as exc:
        yield {"type": "err", "data": f"\n[errore esecuzione: {exc}]\n"}
        yield {"type": "exit", "code": 1}
    finally:
        with _ACTIVE["lock"]:
            if _ACTIVE["proc"] is proc:
                _ACTIVE["proc"] = None
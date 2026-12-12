# Minimalux on RK3566: Installation and Kiosk Setup Notes

This document collects technical specifics, workarounds, and verified configurations for running Minimalux in an ultra-low-power (~4-5W) Kiosk mode on Rockchip RK3566 TV Boxes (e.g., 4GB RAM / 32GB eMMC) running Armbian/Debian Trixie, Weston, and a custom-compiled WPE/Cog.

---

## 1. Hardware Architecture and DRM Management (The Main "Gotcha")

The RK3566 SoC cleanly separates the display subsystem from the 3D GPU, exposing two distinct DRM cards under `/sys/class/drm/`:
* **`card0`**: Manages the display controller and HDMI output (`card0-HDMI-A-1`).
* **`card1` / `renderD128`**: Manages the Mali-G52 graphics core (`fde60000.gpu`) via the **Panfrost** driver.

### The Mesa Trap
Do not attempt to manually force environment variables like `GALLIUM_DRIVER=panfrost` or `WPE_RENDER_NODE=/dev/dri/renderD128` on the main Cog process.
* **Why?** It breaks the `kmsro` (KMS Render Only) rendering pipeline, preventing DMA-BUF buffer sharing between the GPU and the display server. The guaranteed result is an `EGL_NOT_INITIALIZED` crash with `failed to get driver name for fd -1`.
* **The Rule:** Let Mesa and the WPE pipeline automatically negotiate DRI nodes through the Wayland socket without aggressive overrides.

---

## 2. Compositor Configuration (Weston)

To avoid floating windows or unwanted borders, **Weston 14** is configured in pure Kiosk mode.

### File `/etc/xdg/weston/weston.ini`
```ini
[core]
idle-time=0
shell=kiosk-shell.so

[keyboard]
keymap_rules=evdev
```
kiosk-shell.so: Forces any launched Wayland client to natively occupy the entire screen (1920x1080 at 0,0) without needing to pass geometric coordinates or width/height flags to Cog (which the wl platform plugin would ignore).

## 3. Compiling and Launching Cog (WPE WebKit)
The custom Cog binary resides at /app/out/bin/cog with its modules in /app/out/lib/cog/modules.

Mandatory Environment Variables
Before launching Cog or the orchestrator server, the environment requires:

```Bash
export XDG_RUNTIME_DIR=/run/user/0
export LD_LIBRARY_PATH=/app/out/lib
export COG_MODULEDIR=/app/out/lib/cog/modules
# WAYLAND_DISPLAY is typically detected dynamically (e.g., wayland-1)
```
## 4. Official Startup Script (start-milux.sh)
The script located at /root/minimalux/start-milux.sh handles cleaning up orphan instances, launching Weston, socket detection, the Python backend, and the browser in a safe sequence:

```Bash
#!/bin/bash

# 1. Clean up previous instances and orphan sockets
killall cog weston 2>/dev/null
fuser -k 8080/tcp 2>/dev/null
sleep 1
rm -f /run/user/0/wayland-*

# 2. Environment variables for Weston, WPE WebKit, and custom Cog
export XDG_RUNTIME_DIR=/run/user/0
export LD_LIBRARY_PATH=/app/out/lib
export COG_MODULEDIR=/app/out/lib/cog/modules

mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"

# 3. Start Weston in the background
weston --backend=drm-backend.so >/var/log/weston.log 2>&1 &

# Wait for Wayland socket creation and automatically detect its name
for i in $(seq 1 20); do
    SOCKET=$(ls /run/user/0/wayland-[0-9] 2>/dev/null | head -n 1)
    if [ -n "$SOCKET" ]; then
        export WAYLAND_DISPLAY=$(basename "$SOCKET")
        break
    fi
    sleep 0.25
done

if [ -z "$WAYLAND_DISPLAY" ]; then
    echo "Error: Wayland socket not found. Check /var/log/weston.log"
    exit 1
fi

# 4. Start Python backend from the correct working directory
cd /root/minimalux || exit 1
python3 milux.py >/var/log/milux.log 2>&1 &

# Wait for the HTTP server on port 8080 to be ready
for i in $(seq 1 20); do
    if ss -tln | grep -q ":8080 "; then
        break
    fi
    sleep 0.25
done

# 5. Launch Cog browser
exec /app/out/bin/cog -P wl [http://127.0.0.1:8080](http://127.0.0.1:8080)
```
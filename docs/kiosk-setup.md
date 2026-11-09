# Minimalux OS 2.0 — Kiosk Mode & Hardware Acceleration Setup

This guide details the complete procedure for deploying Minimalux OS 2.0 on an **RK3566 TV Box** running Armbian, configured as a standalone Wayland kiosk with full GPU hardware acceleration using **Cage** and **WPE WebKit (Cog)**.

---

## Prerequisites

- Armbian running on RK3566 TV Box (Debian/Ubuntu-based).
- Root / sudo access via SSH.
- Working network connection.

---

## Quick Installation

Run the automated setup script from the root of the project:

```bash
chmod +x setup.sh
./setup.sh
```

## Manual Installation Steps
1. Install GPU Acceleration & Media Libraries
Install Mesa DRI drivers, EGL/GBM graphics buffers, and GStreamer plugins to ensure WPE WebKit operates with full hardware acceleration:

```bash
apt update && apt install -y \
    gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-libav \
    gstreamer1.0-gl \
    libgl1-mesa-dri \
    libegl1 \
    libgbm1 \
    mesa-utils
```

2. Install Wayland Kiosk Stack & Utilities
Install Cage (a minimal kiosk compositor for Wayland), Cog (WPE WebKit launcher), and system dependencies:

```bash
apt install -y \
    weston \
    wayland-protocols \
    libwayland-client0 \
    libwayland-server0 \
    libwpe-1.0-1 \
    libwpebackend-fdo-1.0-1 \
    libwpewebkit-2.0-1 \
    cog \
    cage \
    sqlite3 \
    python3-pip
```

## Running Minimalux OS
Start the Python Core Router (in the background or via systemd service):

```bash
cd /root/minimalux
python3 app.py 
```

Launch the Kiosk UI on Direct DRM Display:

```bash
exec cage -- cog -P wl [http://127.0.0.1:8080](http://127.0.0.1:8080)
```
## Keyboard Shortcuts
ESC / CTRL + ESC: Close the active top window in the right app stack.

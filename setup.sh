#!/bin/bash
# Minimalux OS 2.0 - Kiosk & Graphics Setup Script for RK3566

set -e

echo "=== Minimalux OS: Installing Core & Graphics Dependencies ==="

# 1. Update package list
echo "[+] Updating apt repositories..."
apt update

# 2. Install DRM/KMS, Mesa EGL/GBM, and GStreamer acceleration libraries
echo "[+] Installing Mesa, EGL/GBM, and GStreamer plugins..."
apt install -y \
    gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-libav \
    gstreamer1.0-gl \
    libgl1-mesa-dri \
    libegl1 \
    libgbm1 \
    mesa-utils

# 3. Install Wayland Compositor (Cage), WPE WebKit Browser (Cog), and Utilities
echo "[+] Installing Wayland, Cage compositor, Cog browser, and system tools..."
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

echo "=== Setup completed successfully! ==="
echo "To start Minimalux OS in standalone Kiosk mode, run:"
echo "  python3 /root/minimalux/app.py &"
echo "  exec cage -- cog -P wl http://127.0.0.1:8080"
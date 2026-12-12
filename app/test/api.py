import os
import time

_prev_cpu = None


def _read_cpu_pct():
    global _prev_cpu
    try:
        with open("/proc/stat", "r", encoding="utf-8") as f:
            line = f.readline()
        parts = [int(x) for x in line.split()[1:]]
        idle = parts[3] + (parts[4] if len(parts) > 4 else 0)
        total = sum(parts)
        if _prev_cpu is None:
            _prev_cpu = (total, idle)
            return 0.0
        prev_total, prev_idle = _prev_cpu
        _prev_cpu = (total, idle)
        dt = total - prev_total
        di = idle - prev_idle
        if dt <= 0:
            return 0.0
        return round(max(0.0, min(100.0, (dt - di) * 100.0 / dt)), 1)
    except Exception:
        return 0.0


def _read_uptime():
    try:
        with open("/proc/uptime", "r", encoding="utf-8") as f:
            sec = float(f.read().split()[0])
        hours = int(sec // 3600)
        mins = int((sec % 3600) // 60)
        return f"{hours}h {mins}m"
    except Exception:
        return "n/d"


def _read_load():
    try:
        with open("/proc/loadavg", "r", encoding="utf-8") as f:
            parts = f.read().split()
        return f"{parts[0]} {parts[1]} {parts[2]}"
    except Exception:
        return "n/d"


def _read_mem_info():
    info = {}
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                if ":" in line:
                    k, v = line.split(":", 1)
                    info[k.strip()] = int(v.strip().split()[0])
        total_kb = info.get("MemTotal", 0)
        avail_kb = info.get("MemAvailable", 0)
        used_kb = max(0, total_kb - avail_kb)
        total_mb = total_kb // 1024
        used_mb = used_kb // 1024
        pct = round((used_kb * 100.0 / total_kb), 1) if total_kb > 0 else 0.0
        return f"{used_mb} / {total_mb} MB", pct
    except Exception:
        return "n/d", 0.0


def get_data():
    mem_str, mem_pct = _read_mem_info()
    return {
        "hostname": os.uname().nodename,
        "kernel": os.uname().release,
        "uptime": _read_uptime(),
        "load": _read_load(),
        "memory": mem_str,
        "cpu_pct": _read_cpu_pct(),
        "mem_pct": mem_pct,
        "timestamp": int(time.time()),
    }
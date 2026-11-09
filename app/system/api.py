import os

def get_data():
    # Temperatura SoC RK3566
    try:
        with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
            temp = round(float(f.read().strip()) / 1000.0, 1)
    except:
        temp = 42.5

    # RAM
    try:
        meminfo = {}
        with open('/proc/meminfo', 'r') as f:
            for line in f:
                parts = line.split(':')
                if len(parts) == 2:
                    meminfo[parts[0].strip()] = int(parts[1].split()[0])
        total = meminfo.get('MemTotal', 1)
        free = meminfo.get('MemAvailable', meminfo.get('MemFree', 0))
        ram = round(((total - free) / total) * 100, 1)
    except:
        ram = 0.0

    # Disco
    try:
        st = os.statvfs('/')
        total = st.f_blocks * st.f_frsize
        free = st.f_bavail * st.f_frsize
        disk = round(((total - free) / total) * 100, 1)
    except:
        disk = 0.0

    # CPU Load
    try:
        load1, _, _ = os.getloadavg()
        cpu = min(round((load1 / 4.0) * 100, 1), 100.0)
    except:
        cpu = 0.0

    return {
        "temp": temp,
        "ram": ram,
        "disk": disk,
        "cpu": cpu
    }
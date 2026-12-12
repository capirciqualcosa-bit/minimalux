import datetime

_last_minute = None
_cached_svg = None


def get_data():
    global _last_minute, _cached_svg

    now = datetime.datetime.now()
    if now.minute != _last_minute or _cached_svg is None:
        hour = now.hour % 12
        minute = now.minute
        hour_angle = (hour * 30) + (minute * 0.5)
        min_angle = minute * 6

        _last_minute = now.minute
        _cached_svg = {
            "#svg-hour": {"transform": f"rotate({hour_angle} 12 13)"},
            "#svg-minute": {"transform": f"rotate({min_angle} 12 13)"},
        }

    return {"svg": _cached_svg}
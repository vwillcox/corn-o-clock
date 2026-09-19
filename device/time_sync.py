# Fetches local wall-clock time (with DST already applied) for a given IANA
# timezone name from timeapi.io, and sets the Pico's RTC from it.
#
# We use an HTTP time API rather than raw NTP because NTP only gives UTC;
# doing correct local-time/DST math on-device would need a timezone
# database we don't want to carry around on a microcontroller.

import machine
import urequests

WEEKDAYS = {
    "Monday": 0, "Tuesday": 1, "Wednesday": 2, "Thursday": 3,
    "Friday": 4, "Saturday": 5, "Sunday": 6,
}

API_URL = "https://timeapi.io/api/time/current/zone?timeZone={}"


def sync_time(timezone):
    try:
        response = urequests.get(API_URL.format(timezone), timeout=10)
    except Exception:
        return False

    try:
        if response.status_code != 200:
            return False
        data = response.json()
    except Exception:
        return False
    finally:
        response.close()

    try:
        weekday = WEEKDAYS.get(data.get("dayOfWeek"), 0)
        machine.RTC().datetime((
            data["year"], data["month"], data["day"], weekday,
            data["hour"], data["minute"], data["seconds"], 0,
        ))
        return True
    except Exception:
        return False

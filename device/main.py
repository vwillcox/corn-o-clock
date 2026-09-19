# Boot entry point.
#
# - Hold Y for ~1.5s at power-on to wipe the saved Wi-Fi config and force
#   the setup portal to run again (e.g. to switch networks).
# - No Wi-Fi config saved -> run the setup portal.
# - Wi-Fi config saved -> run the clock.

import time

from picounicorn import PicoUnicorn

import config

pu = PicoUnicorn()
width, height = pu.get_width(), pu.get_height()


def clear():
    for x in range(width):
        for y in range(height):
            pu.set_pixel(x, y, 0, 0, 0)


clear()

cfg = config.load()

if pu.is_pressed(pu.BUTTON_Y):
    pu.set_pixel(0, 0, 60, 0, 0)
    time.sleep(1.5)
    if pu.is_pressed(pu.BUTTON_Y):
        cfg["wifi"] = None
        config.save(cfg)
    clear()

if not cfg.get("wifi"):
    import portal
    portal.run_setup(pu, cfg)
else:
    import clock_app
    clock_app.run(pu, cfg)

# The running clock: connects to Wi-Fi, keeps the RTC synced, renders
# HH:MM on the LED matrix, and handles button input.
#
# Buttons:
#   A - tap: cycle colour. hold: jump to animated rainbow fade
#   B - tap: cycle brightness. hold: show today's date (DD MM) instead of the time
#   X - toggle 12h / 24h display
#   Y - toggle display on/off (night mode)

import time

import phew

import colours
import config
import font3x6
from time_sync import sync_time

SYNC_INTERVAL_MS = 60 * 60 * 1000  # re-sync time hourly
WIFI_RETRY_INTERVAL_MS = 30 * 1000


def run(pu, cfg):
    width, height = pu.get_width(), pu.get_height()

    def clear():
        for x in range(width):
            for y in range(height):
                pu.set_pixel(x, y, 0, 0, 0)

    def set_status(rgb):
        pu.set_pixel(0, 6, *rgb)

    ssid = cfg["wifi"]["ssid"]
    password = cfg["wifi"]["password"]

    ip = None
    for _attempt in range(2):
        set_status((0, 0, 40))
        ip = phew.connect_to_wifi(ssid, password, timeout_seconds=20)
        if ip:
            break

    if not ip:
        # Connecting failed twice - most likely a typo in the SSID/password
        # (or the network is briefly unreachable). Don't erase the saved
        # config: if it was transient, the next power cycle will just work.
        # Instead drop into the setup portal so it can be corrected now,
        # with the SSID pre-filled for convenience.
        set_status((60, 0, 0))
        time.sleep(1)
        clear()
        import portal
        portal.run_setup(
            pu, cfg, prefill_ssid=ssid,
            error="Couldn't connect to '{}'. Check the password (mobile "
                  "keyboards sometimes autocapitalize it) and try again.".format(ssid),
        )
        return  # unreachable: run_setup ends in machine.reset()

    clear()

    palette_index = cfg.get("palette_index", 0)
    rainbow_active = cfg.get("rainbow_active", False)
    brightness_index = cfg.get("brightness_index", 2)
    hour12 = cfg.get("hour12", False)
    display_on = cfg.get("display_on", True)

    last_sync_ms = None
    last_wifi_attempt_ms = 0

    def try_sync():
        nonlocal last_sync_ms
        set_status((40, 20, 0))
        sync_time(cfg.get("timezone", "Europe/London"))
        last_sync_ms = time.ticks_ms()
        set_status((0, 0, 0))

    try_sync()

    prev_pressed = {"X": False, "Y": False}
    last_fire_ms = {"X": 0, "Y": 0}
    DEBOUNCE_MS = 250
    LONG_PRESS_MS = 600

    def pressed_edge(name, button):
        # Rising-edge detect with a debounce hold-off, since mechanical
        # button bounce can otherwise register one physical press as two
        # rapid edges (toggle, then immediately un-toggle).
        is_down = pu.is_pressed(button)
        fired = False
        if is_down and not prev_pressed[name]:
            now = time.ticks_ms()
            if time.ticks_diff(now, last_fire_ms[name]) > DEBOUNCE_MS:
                fired = True
                last_fire_ms[name] = now
        prev_pressed[name] = is_down
        return fired

    def make_tap_hold_tracker(button):
        # BUTTON_A and BUTTON_B both distinguish a quick tap from a hold,
        # so they need down-since/hold-fired tracking rather than the
        # simple rising-edge check X and Y use. Returns a poll() function
        # giving (short, long_edge, holding):
        #   short     - fires once when released, if it was a quick tap
        #   long_edge - fires once, the moment a hold crosses the threshold
        #   holding   - true on every poll for as long as the hold continues
        state = {"down_since": None, "long_fired": False, "last_action_ms": 0}

        def poll():
            now = time.ticks_ms()
            is_down = pu.is_pressed(button)
            short = False
            long_edge = False
            holding = False
            if is_down:
                if state["down_since"] is None:
                    state["down_since"] = now
                    state["long_fired"] = False
                else:
                    held_ms = time.ticks_diff(now, state["down_since"])
                    if held_ms >= LONG_PRESS_MS:
                        holding = True
                        if not state["long_fired"] and time.ticks_diff(now, state["last_action_ms"]) > DEBOUNCE_MS:
                            state["long_fired"] = True
                            state["last_action_ms"] = now
                            long_edge = True
            else:
                if state["down_since"] is not None:
                    held_ms = time.ticks_diff(now, state["down_since"])
                    if not state["long_fired"] and held_ms >= 20:
                        if time.ticks_diff(now, state["last_action_ms"]) > DEBOUNCE_MS:
                            state["last_action_ms"] = now
                            short = True
                    state["down_since"] = None
                    state["long_fired"] = False
            return short, long_edge, holding

        return poll

    poll_button_a = make_tap_hold_tracker(pu.BUTTON_A)
    poll_button_b = make_tap_hold_tracker(pu.BUTTON_B)

    while True:
        now = time.ticks_ms()

        if last_sync_ms is None or time.ticks_diff(now, last_sync_ms) > SYNC_INTERVAL_MS:
            if not phew.is_connected_to_wifi():
                if time.ticks_diff(now, last_wifi_attempt_ms) > WIFI_RETRY_INTERVAL_MS:
                    last_wifi_attempt_ms = now
                    phew.connect_to_wifi(ssid, password, timeout_seconds=10)
            if phew.is_connected_to_wifi():
                try_sync()
            else:
                last_sync_ms = now  # avoid retrying every loop while offline

        settings_changed = False

        a_short, a_long, _ = poll_button_a()
        if a_long:
            rainbow_active = True
            settings_changed = True
        elif a_short:
            rainbow_active = False
            palette_index = (palette_index + 1) % len(colours.PALETTES)
            settings_changed = True

        b_short, _, show_date = poll_button_b()
        if b_short:
            brightness_index = (brightness_index + 1) % len(colours.BRIGHTNESS_LEVELS)
            settings_changed = True

        if pressed_edge("X", pu.BUTTON_X):
            hour12 = not hour12
            settings_changed = True
        if pressed_edge("Y", pu.BUTTON_Y):
            display_on = not display_on
            settings_changed = True

        if settings_changed:
            cfg["palette_index"] = palette_index
            cfg["rainbow_active"] = rainbow_active
            cfg["brightness_index"] = brightness_index
            cfg["hour12"] = hour12
            cfg["display_on"] = display_on
            config.save(cfg)

        if not display_on:
            clear()
        else:
            t = time.localtime()
            base_rgb = colours.rainbow_rgb(now) if rainbow_active else colours.PALETTES[palette_index]
            rgb = colours.scale(base_rgb, colours.BRIGHTNESS_LEVELS[brightness_index])

            if show_date:
                day, month = t[2], t[1]
                font3x6.draw_digit(pu, 0, 0, day // 10, rgb)
                font3x6.draw_digit(pu, 4, 0, day % 10, rgb)
                font3x6.draw_digit(pu, 9, 0, month // 10, rgb)
                font3x6.draw_digit(pu, 13, 0, month % 10, rgb)
                pu.set_pixel(7, 1, 0, 0, 0)
                pu.set_pixel(7, 4, 0, 0, 0)
            else:
                hour, minute, second = t[3], t[4], t[5]

                display_hour = hour
                if hour12:
                    display_hour = hour % 12
                    if display_hour == 0:
                        display_hour = 12

                font3x6.draw_digit(pu, 0, 0, display_hour // 10, rgb)
                font3x6.draw_digit(pu, 4, 0, display_hour % 10, rgb)
                font3x6.draw_digit(pu, 9, 0, minute // 10, rgb)
                font3x6.draw_digit(pu, 13, 0, minute % 10, rgb)

                colon_rgb = rgb if (second % 2 == 0) else (0, 0, 0)
                pu.set_pixel(7, 1, *colon_rgb)
                pu.set_pixel(7, 4, *colon_rgb)

        time.sleep(0.08)

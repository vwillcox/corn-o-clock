# Colour palette cycled by BUTTON_A (tap), and brightness levels cycled by
# BUTTON_B. Add/reorder entries here to change what's available on the
# clock. Holding BUTTON_A jumps straight to the animated rainbow fade
# (see rainbow_rgb below) instead of cycling through this list.

PALETTES = [
    (255, 255, 255),  # white
    (255, 40, 40),    # red
    (255, 120, 0),    # orange
    (255, 220, 0),    # yellow
    (60, 255, 60),    # green
    (0, 255, 170),    # spring green
    (0, 170, 255),    # sky blue
    (80, 80, 255),    # blue
    (200, 0, 255),    # purple
    (255, 0, 140),    # pink
]

BRIGHTNESS_LEVELS = [0.04, 0.10, 0.22, 0.4, 0.65, 1.0]

RAINBOW_CYCLE_MS = 6000  # time for one full hue rotation


def scale(rgb, brightness):
    return (int(rgb[0] * brightness), int(rgb[1] * brightness), int(rgb[2] * brightness))


def hsv_to_rgb(h, s, v):
    """h in degrees [0, 360), s and v in [0, 1]."""
    h = h % 360
    c = v * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = v - c
    if h < 60:
        r, g, b = c, x, 0
    elif h < 120:
        r, g, b = x, c, 0
    elif h < 180:
        r, g, b = 0, c, x
    elif h < 240:
        r, g, b = 0, x, c
    elif h < 300:
        r, g, b = x, 0, c
    else:
        r, g, b = c, 0, x
    return (int((r + m) * 255), int((g + m) * 255), int((b + m) * 255))


def rainbow_rgb(now_ms):
    hue = (now_ms % RAINBOW_CYCLE_MS) / RAINBOW_CYCLE_MS * 360
    return hsv_to_rgb(hue, 1.0, 1.0)

import ujson

CONFIG_PATH = "/config.json"

DEFAULTS = {
    "wifi": None,              # {"ssid": ..., "password": ...} once configured
    "timezone": "Europe/London",
    "palette_index": 0,
    "rainbow_active": False,
    "brightness_index": 2,
    "hour12": False,
    "display_on": True,
}


def load():
    try:
        with open(CONFIG_PATH) as f:
            data = ujson.load(f)
    except (OSError, ValueError):
        data = {}
    cfg = dict(DEFAULTS)
    cfg.update(data)
    return cfg


def save(cfg):
    with open(CONFIG_PATH, "w") as f:
        ujson.dump(cfg, f)

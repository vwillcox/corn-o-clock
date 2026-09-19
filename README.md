# corn-o-clock 🦄🕐

A Wi-Fi desk clock for the [Pimoroni Pico Unicorn Pack](https://shop.pimoroni.com/products/pico-unicorn-pack)
(16x7 RGB LED matrix + 4 buttons) on a Raspberry Pi Pico W.

- First boot: hosts its own Wi-Fi hotspot with a setup page to enter your
  home Wi-Fi details and timezone.
- Normal use: connects to your Wi-Fi, fetches the correct local time
  (DST-aware) over the internet, and displays HH:MM.
- Buttons:
  - **A** - tap: cycle colour (10 presets). hold: jump to an animated
    rainbow fade.
  - **B** - tap: cycle brightness (6 levels). hold: show today's date
    (`DD MM`) instead of the time, for as long as it's held.
  - **X** - toggle 12h / 24h display.
  - **Y** - toggle display on/off (night mode).
  - Hold **Y** for ~1.5s while powering on / resetting the board to wipe
    the saved Wi-Fi and re-run the setup portal (e.g. to switch networks).

## Requirements

The board must already be running MicroPython with Pimoroni's `picounicorn`
module built in (the standard Pimoroni "Pico W" MicroPython firmware from
https://github.com/pimoroni/pimoroni-pico/releases — not stock MicroPython).
This project only checked that `picounicorn`, `network`, `urequests` and
`ntptime` are available on the board; if you flash a fresh/stock MicroPython
build, `picounicorn` won't be there and you'll need Pimoroni's firmware.

## Deploying

```
tools/deploy.sh /dev/ttyACM0   # replace with your board's serial port
```

This copies everything in `device/` (the app code + the vendored `phew`
library) onto the Pico's filesystem as `main.py`, `config.py`, etc., and
resets the board. The first time, it also creates a local `.venv` with
[mpremote](https://pypi.org/project/mpremote/) installed (see
`tools/deploy.sh`'s prerequisites below).

To find the right serial port, unplug/replug the board and check
`ls /dev/ttyACM*` (Linux).

### Prerequisites on your computer

```
python3 -m venv .venv
./.venv/bin/pip install mpremote
```

## First-time setup

1. After deploying, the clock has no saved Wi-Fi, so it starts a hotspot
   called **"corn-o-clock setup"** (password: `unicornclock`).
2. Connect to that network from your phone or laptop. Most devices will
   pop up a "sign in to network" prompt automatically; if not, open
   `http://192.168.4.1/` in a browser.
3. Enter your Wi-Fi network name, password, and timezone (as an IANA name,
   e.g. `Europe/London`, `America/New_York`) and submit. Use the "show
   password" checkbox to double check it before submitting - mobile
   keyboards love to autocapitalize/autocorrect a case-sensitive password.
4. The clock saves the settings and restarts, connecting to your Wi-Fi and
   syncing the time.

**If `192.168.4.1` won't load:** the hotspot has no internet, so phones
often silently keep routing web traffic over mobile data instead of it.
Turn off mobile data (or use airplane mode + Wi-Fi only) while you're on
the setup network, then try again. Also make sure you type the address
with an explicit `http://` prefix - some browsers auto-upgrade a bare IP
to `https://`, which fails against this plain-HTTP setup server.

## How it works

- `main.py` - boot logic: decides whether to run the setup portal or the
  clock, and handles the "hold Y at boot" reset.
- `portal.py` - Wi-Fi access point + captive-portal web form (built on
  Pimoroni's `phew` library, vendored in `device/phew/`).
- `clock_app.py` - connects to Wi-Fi, keeps time synced, renders the
  display, and handles button presses (including tap-vs-hold detection for
  A and B).
- `time_sync.py` - fetches DST-aware local time from the free
  [timeapi.io](https://timeapi.io) service and sets the Pico's RTC.
  (`worldtimeapi.org`, the more commonly cited example, was down when this
  was built, so this uses timeapi.io instead — same idea, swap the URL in
  `time_sync.py` if you'd rather use a different time API.)
- `font3x6.py` / `colours.py` - the tiny digit font, colour/brightness
  tables, and the rainbow-fade colour function.
- `config.py` - loads/saves `/config.json` on the board (Wi-Fi creds,
  timezone, and your last-used colour/brightness/format/on-off settings so
  they survive a reboot).

## Extending it

`clock_app.run()`'s main loop is a simple `while True` that polls buttons
and re-renders each pass. To add a new mode, the natural place is a new
button combo (see `make_tap_hold_tracker` for tap/hold detection) or a
"page" concept cycling through render functions - the loop structure is
deliberately kept flat so that's a small change rather than a rewrite.

## Libraries & credits

- [`picounicorn`](https://github.com/pimoroni/pimoroni-pico/tree/main/micropython/modules/pico_unicorn) -
  Pimoroni's MicroPython driver for the LED matrix + buttons. Comes baked
  into Pimoroni's Pico W MicroPython firmware; not vendored in this repo.
- [`phew`](https://github.com/pimoroni/phew) by Pimoroni Ltd - the Wi-Fi
  access-point/web-server/DNS-catchall library behind the setup portal.
  Vendored unmodified in `device/phew/` (MIT licensed, see
  `device/phew/LICENSE`).
- `urequests`, `ntptime`, `uasyncio`/`asyncio` - part of the standard
  MicroPython library set included in Pimoroni's firmware; not vendored.
- [timeapi.io](https://timeapi.io) - free web API used to fetch DST-aware
  local time (no API key, no library - just an HTTPS GET).
- [`mpremote`](https://pypi.org/project/mpremote/) - used by
  `tools/deploy.sh` on the development machine to copy files to the board
  over USB; not part of the code that runs on the Pico.

## License

MIT - see [`LICENSE`](LICENSE). The vendored `phew` library keeps its own
MIT license and Pimoroni Ltd copyright notice in `device/phew/LICENSE`.

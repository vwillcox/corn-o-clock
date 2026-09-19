# Self-hosted Wi-Fi setup: puts the Pico into access-point mode, runs a
# captive-portal-style web server (via the vendored `phew` library) so you
# can enter your home Wi-Fi details from a phone/laptop, saves them, and
# reboots into the normal clock.

import asyncio
import machine

import phew
from phew import server, dns

import config

AP_SSID = "corn-o-clock setup"
AP_PASSWORD = "unicornclock"  # WPA2, min 8 chars. Change here if you like.

PAGE_STYLE = """
<style>
  body { font-family: sans-serif; background: #111; color: #eee; margin: 0;
         padding: 2rem 1.2rem; }
  h1 { font-size: 1.3rem; }
  label { display: block; margin-top: 1rem; font-size: 0.9rem; opacity: 0.8; }
  input { width: 100%; box-sizing: border-box; padding: 0.6rem; margin-top: 0.3rem;
          border-radius: 6px; border: 1px solid #444; background: #222; color: #eee;
          font-size: 1rem; }
  button { margin-top: 1.5rem; width: 100%; padding: 0.8rem; border-radius: 6px;
           border: none; background: #6a3df5; color: white; font-size: 1rem; }
  .err { color: #ff6b6b; }
  .show-pw { display: flex; align-items: center; gap: 0.5rem; margin-top: 0.5rem;
             font-size: 0.85rem; opacity: 0.8; }
  .show-pw input { width: auto; }
  .show-pw label { display: inline; margin-top: 0; }
</style>
"""

# Phone keyboards love to autocapitalize/autocorrect the first letter of a
# text field, which silently corrupts a case-sensitive Wi-Fi password or
# SSID. These attributes turn that off. There's also a show/hide toggle so
# you can actually check what you typed before submitting.
NO_ASSIST = 'autocapitalize="off" autocorrect="off" autocomplete="off" spellcheck="false"'

TOGGLE_SCRIPT = """
<script>
function togglePw() {
  var f = document.getElementById('pw');
  f.type = f.type === 'password' ? 'text' : 'password';
}
</script>
"""


def _render_index(error=None, ssid_value=""):
    error_html = "<p class='err'>{}</p>".format(error) if error else ""
    return """<!doctype html><html><head><meta name="viewport"
content="width=device-width, initial-scale=1">{style}</head><body>
<h1>corn-o-clock Wi-Fi Setup</h1>
{error}
<form method="POST" action="/configure">
  <label>Wi-Fi network name (SSID)
    <input name="ssid" value="{ssid}" required autofocus {no_assist}>
  </label>
  <label>Wi-Fi password
    <input id="pw" name="password" type="password" {no_assist}>
  </label>
  <div class="show-pw">
    <input type="checkbox" id="showpw" onclick="togglePw()">
    <label for="showpw">show password</label>
  </div>
  <label>Timezone (IANA name, e.g. Europe/London)
    <input name="timezone" value="Europe/London" {no_assist}>
  </label>
  <button type="submit">Save &amp; Connect</button>
</form>
{script}
</body></html>""".format(style=PAGE_STYLE, error=error_html, ssid=ssid_value,
                          no_assist=NO_ASSIST, script=TOGGLE_SCRIPT)


def _render_success(ssid):
    return """<!doctype html><html><head><meta name="viewport"
content="width=device-width, initial-scale=1">{style}</head><body>
<h1>Saved</h1>
<p>Trying to connect to <b>{ssid}</b>. The clock is restarting now &mdash;
this page won't update, you can close it.</p>
</body></html>""".format(style=PAGE_STYLE, ssid=ssid)


def _schedule_reset(delay_seconds=2):
    async def _do_reset():
        await asyncio.sleep(delay_seconds)
        machine.reset()
    asyncio.create_task(_do_reset())


def run_setup(pu, cfg, prefill_ssid="", error=None):
    """Blocks forever (until the config is saved and the board resets)."""
    pu.set_pixel(0, 0, 0, 0, 60)  # dim blue: "in setup mode"

    wlan = phew.access_point(AP_SSID, AP_PASSWORD)
    ip = wlan.ifconfig()[0]
    dns.run_catchall(ip)

    @server.route("/", methods=["GET"])
    def index(request):
        return _render_index(error=error, ssid_value=prefill_ssid)

    @server.route("/configure", methods=["POST"])
    def configure(request):
        ssid = request.form.get("ssid", "").strip()
        password = request.form.get("password", "")
        timezone = request.form.get("timezone", "").strip() or "Europe/London"

        if not ssid:
            return _render_index(error="Please enter a network name.", ssid_value=ssid), 400

        cfg["wifi"] = {"ssid": ssid, "password": password}
        cfg["timezone"] = timezone
        config.save(cfg)

        pu.set_pixel(0, 0, 0, 60, 0)  # dim green: "saved"
        _schedule_reset()
        return _render_success(ssid)

    @server.catchall()
    def catchall(request):
        return server.redirect("http://{}/".format(ip))

    server.run()

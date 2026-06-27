"""
OBS Race Timer Controller
=========================
Load this in OBS: Tools -> Scripts -> + -> Select this file

WHAT IT DOES:
  - Adds hotkeys in OBS Settings > Hotkeys to start/stop/reset each timer
  - Sends JavaScript commands directly into the Browser Sources
  - Shows a control dock in the Scripts dialog

HOTKEYS (assign in OBS Settings > Hotkeys after loading):
  RACE_START_ALL   -> Start BOTH timers at once
  RACE_STOP_A      -> Stop Bot A timer (Bot A finished)
  RACE_STOP_B      -> Stop Bot B timer (Bot B finished)
  RACE_WINNER_A    -> Stop Bot A + show WINNER label
  RACE_WINNER_B    -> Stop Bot B + show WINNER label
  RACE_RESET_ALL   -> Reset BOTH timers to 00:00.00

BROWSER SOURCE NAMES (must match exactly in OBS):
  Change TIMER_A_SOURCE and TIMER_B_SOURCE below to match your source names.
"""

import obspython as obs

# ─────────────────────────────────────────
#  CONFIGURE THESE TO MATCH YOUR OBS SCENE
# ─────────────────────────────────────────
TIMER_A_SOURCE = "Timer A"   # <-- Name of your Browser Source for Bot A
TIMER_B_SOURCE = "Timer B"   # <-- Name of your Browser Source for Bot B
# ─────────────────────────────────────────

hotkey_ids = {}


def send_js(source_name, command):
    """Send a JavaScript command to a Browser Source by name."""
    source = obs.obs_get_source_by_name(source_name)
    if source is None:
        print(f"[Race Timer] ⚠️  Could not find source: '{source_name}'")
        print(f"[Race Timer]    Make sure the Browser Source is named exactly: '{source_name}'")
        return

    # obs_browser_source_execute_script is the correct API
    # It takes the source directly (no extra activation call needed)
    obs.obs_browser_source_execute_script(
        source,
        f"window.timerCommand('{command}');"
    )
    obs.obs_source_release(source)


# ── Hotkey callback factories ──────────────────────────────────────────────────

def make_callback(action):
    def callback(pressed):
        if pressed:
            execute_action(action)
    return callback


def execute_action(action):
    if action == "start_all":
        print("[Race Timer] ▶ Starting BOTH timers")
        send_js(TIMER_A_SOURCE, "start")
        send_js(TIMER_B_SOURCE, "start")

    elif action == "stop_a":
        print("[Race Timer] ⏹ Stopping Bot A")
        send_js(TIMER_A_SOURCE, "stop")

    elif action == "stop_b":
        print("[Race Timer] ⏹ Stopping Bot B")
        send_js(TIMER_B_SOURCE, "stop")

    elif action == "winner_a":
        print("[Race Timer] 🏆 Bot A is WINNER")
        send_js(TIMER_A_SOURCE, "winner")

    elif action == "winner_b":
        print("[Race Timer] 🏆 Bot B is WINNER")
        send_js(TIMER_B_SOURCE, "winner")

    elif action == "reset_all":
        print("[Race Timer] 🔄 Resetting BOTH timers")
        send_js(TIMER_A_SOURCE, "reset")
        send_js(TIMER_B_SOURCE, "reset")


# ── OBS Script Lifecycle ───────────────────────────────────────────────────────

def script_description():
    return """<h2>🏁 Race Timer Controller</h2>
<p>Controls Bot A and Bot B browser source timers.</p>
<p><b>After loading:</b> Go to <i>Settings → Hotkeys</i> and assign keys to each action.</p>
<hr>
<p><b>Browser Source names must match exactly:</b><br>
Default: "Timer A" and "Timer B"<br>
(Change in script Properties if needed)</p>"""


def script_properties():
    props = obs.obs_properties_create()
    obs.obs_properties_add_text(props, "source_a", "Bot A Browser Source Name", obs.OBS_TEXT_DEFAULT)
    obs.obs_properties_add_text(props, "source_b", "Bot B Browser Source Name", obs.OBS_TEXT_DEFAULT)

    # Manual control buttons in the Scripts dialog
    obs.obs_properties_add_button(props, "btn_start_all",  "▶  Start Both",    lambda p, prop: execute_action("start_all")  or True)
    obs.obs_properties_add_button(props, "btn_stop_a",     "⏹  Stop Bot A",    lambda p, prop: execute_action("stop_a")     or True)
    obs.obs_properties_add_button(props, "btn_stop_b",     "⏹  Stop Bot B",    lambda p, prop: execute_action("stop_b")     or True)
    obs.obs_properties_add_button(props, "btn_winner_a",   "🏆 Bot A Winner",  lambda p, prop: execute_action("winner_a")   or True)
    obs.obs_properties_add_button(props, "btn_winner_b",   "🏆 Bot B Winner",  lambda p, prop: execute_action("winner_b")   or True)
    obs.obs_properties_add_button(props, "btn_reset_all",  "🔄 Reset Both",    lambda p, prop: execute_action("reset_all")  or True)

    return props


def script_defaults(settings):
    obs.obs_data_set_default_string(settings, "source_a", "Timer A")
    obs.obs_data_set_default_string(settings, "source_b", "Timer B")


def script_update(settings):
    global TIMER_A_SOURCE, TIMER_B_SOURCE
    TIMER_A_SOURCE = obs.obs_data_get_string(settings, "source_a")
    TIMER_B_SOURCE = obs.obs_data_get_string(settings, "source_b")
    print(f"[Race Timer] Source A: '{TIMER_A_SOURCE}' | Source B: '{TIMER_B_SOURCE}'")


def script_load(settings):
    global hotkey_ids

    actions = {
        "RACE_START_ALL":  ("start_all",  "Race: Start Both Timers"),
        "RACE_STOP_A":     ("stop_a",     "Race: Stop Bot A"),
        "RACE_STOP_B":     ("stop_b",     "Race: Stop Bot B"),
        "RACE_WINNER_A":   ("winner_a",   "Race: Bot A is Winner"),
        "RACE_WINNER_B":   ("winner_b",   "Race: Bot B is Winner"),
        "RACE_RESET_ALL":  ("reset_all",  "Race: Reset Both Timers"),
    }

    for hk_id, (action, description) in actions.items():
        cb = make_callback(action)
        hid = obs.obs_hotkey_register_frontend(hk_id, description, cb)
        hotkey_ids[hk_id] = (hid, cb)

        # Restore saved hotkey binding if any
        saved_array = obs.obs_data_get_array(settings, hk_id)
        obs.obs_hotkey_load(hid, saved_array)
        obs.obs_data_array_release(saved_array)

    print("[Race Timer] ✅ Script loaded. Go to Settings > Hotkeys to assign keys.")


def script_save(settings):
    for hk_id, (hid, _) in hotkey_ids.items():
        arr = obs.obs_hotkey_save(hid)
        obs.obs_data_set_array(settings, hk_id, arr)
        obs.obs_data_array_release(arr)


def script_unload():
    for hk_id, (hid, _) in hotkey_ids.items():
        obs.obs_hotkey_unregister(hid)
    print("[Race Timer] Script unloaded.")
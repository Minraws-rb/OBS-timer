"""
OBS Race Timer Controller - WebSocket method
Python runs a tiny WebSocket server on port 5678.
HTML timers connect to it and receive commands instantly.

REQUIRES: websocket-server library
  Install it ONCE by running this in CMD:
  pip install websocket-server
"""

import obspython as obs
import threading
import json

# Try to import websocket-server
try:
    from websocket_server import WebsocketServer
    WS_AVAILABLE = True
except ImportError:
    WS_AVAILABLE = False
    print("[Race Timer] ERROR: websocket-server not installed!")
    print("[Race Timer] Open CMD and run:  pip install websocket-server")

PORT = 5678
server = None
server_thread = None
hotkey_ids = {}


def broadcast(command):
    """Send command to all connected browser sources."""
    global server
    if server is None:
        print("[Race Timer] Server not running!")
        return
    msg = json.dumps({"cmd": command})
    server.send_message_to_all(msg)
    print(f"[Race Timer] Broadcast: {command}")


def execute_action(action):
    if action == "start_all":
        print("[Race Timer] Starting BOTH timers")
        broadcast("start_a")
        broadcast("start_b")
    elif action == "stop_a":
        broadcast("stop_a")
    elif action == "stop_b":
        broadcast("stop_b")
    elif action == "winner_a":
        broadcast("winner_a")
    elif action == "winner_b":
        broadcast("winner_b")
    elif action == "reset_all":
        broadcast("reset_a")
        broadcast("reset_b")


def make_callback(action):
    def callback(pressed):
        if pressed:
            execute_action(action)
    return callback


def start_server():
    global server
    server = WebsocketServer(host="127.0.0.1", port=PORT)
    server.set_fn_new_client(on_connect)
    server.set_fn_client_left(on_disconnect)
    print(f"[Race Timer] WebSocket server started on ws://127.0.0.1:{PORT}")
    server.run_forever()


def on_connect(client, srv):
    print(f"[Race Timer] Timer connected: {client['id']}")


def on_disconnect(client, srv):
    print(f"[Race Timer] Timer disconnected: {client['id']}")


# ── OBS Script API ──────────────────────────────────────────────────────────

def script_description():
    return (
        "<h2>Race Timer Controller</h2>"
        "<p>Uses WebSocket to control timers.</p>"
        "<p><b>First time setup:</b> Open CMD and run:<br>"
        "<code>pip install websocket-server</code></p>"
        "<p>Assign hotkeys in <i>Settings &rarr; Hotkeys</i>.</p>"
    )


def script_properties():
    props = obs.obs_properties_create()
    obs.obs_properties_add_button(props, "btn_start_all", "▶ Start Both",   lambda p, prop: execute_action("start_all") or True)
    obs.obs_properties_add_button(props, "btn_stop_a",    "⏹ Stop Bot A",   lambda p, prop: execute_action("stop_a")    or True)
    obs.obs_properties_add_button(props, "btn_stop_b",    "⏹ Stop Bot B",   lambda p, prop: execute_action("stop_b")    or True)
    obs.obs_properties_add_button(props, "btn_winner_a",  "🏆 Bot A Winner", lambda p, prop: execute_action("winner_a")  or True)
    obs.obs_properties_add_button(props, "btn_winner_b",  "🏆 Bot B Winner", lambda p, prop: execute_action("winner_b")  or True)
    obs.obs_properties_add_button(props, "btn_reset_all", "🔄 Reset Both",   lambda p, prop: execute_action("reset_all") or True)
    return props


def script_load(settings):
    global server_thread, hotkey_ids

    if not WS_AVAILABLE:
        print("[Race Timer] Cannot start: websocket-server not installed.")
        print("[Race Timer] Run in CMD:  pip install websocket-server")
        return

    # Start WebSocket server in background thread
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # Register hotkeys
    actions = {
        "RACE_START_ALL": ("start_all", "Race: Start Both Timers"),
        "RACE_STOP_A":    ("stop_a",    "Race: Stop Bot A"),
        "RACE_STOP_B":    ("stop_b",    "Race: Stop Bot B"),
        "RACE_WINNER_A":  ("winner_a",  "Race: Bot A is Winner"),
        "RACE_WINNER_B":  ("winner_b",  "Race: Bot B is Winner"),
        "RACE_RESET_ALL": ("reset_all", "Race: Reset Both Timers"),
    }
    for hk_id, (action, description) in actions.items():
        cb = make_callback(action)
        hid = obs.obs_hotkey_register_frontend(hk_id, description, cb)
        hotkey_ids[hk_id] = (hid, cb)
        saved_array = obs.obs_data_get_array(settings, hk_id)
        obs.obs_hotkey_load(hid, saved_array)
        obs.obs_data_array_release(saved_array)

    print("[Race Timer] Script loaded OK.")


def script_save(settings):
    for hk_id, (hid, _) in hotkey_ids.items():
        arr = obs.obs_hotkey_save(hid)
        obs.obs_data_set_array(settings, hk_id, arr)
        obs.obs_data_array_release(arr)


def script_unload():
    global server
    if server:
        server.shutdown_gracefully()
        server = None
    for hk_id, (hid, _) in hotkey_ids.items():
        obs.obs_hotkey_unregister(hid)
    print("[Race Timer] Script unloaded.")

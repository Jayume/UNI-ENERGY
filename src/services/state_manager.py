import json
import os

STATE_FILE = "src/storage/user_state.json"


def load_state():
    if not os.path.exists(STATE_FILE):
        return {}
    with open(STATE_FILE, "r") as f:
        return json.load(f)


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=4)


def get_user_state(user_id):
    state = load_state()
    return state.get(str(user_id), {})


def update_user_state(user_id, new_data):
    state = load_state()
    state[str(user_id)] = {**state.get(str(user_id), {}), **new_data}
    save_state(state)


def clear_user_state(user_id):
    state = load_state()
    if str(user_id) in state:
        del state[str(user_id)]
    save_state(state)

# storage.py
# Saves and loads all session data to disk so the app
# resumes exactly where you left off after a restart.

import os
import json

# Save file lives in the same folder as the app
SAVE_FILE = os.path.join(os.path.dirname(__file__), "session_data.json")


def save_session(state: dict):
    """
    Save the following to disk:
    - conversations  (list of saved chats with names + history)
    - conv_counter   (so IDs don't restart from 0)
    - mode           (notes or solve)
    - active_conv_id (which conversation was open)

    Note: vectorstore and chain are NOT saved — they are
    rebuilt from uploaded files each session (files aren't saved).
    """
    data = {
        "conversations":  state.get("conversations", []),
        "conv_counter":   state.get("conv_counter", 0),
        "mode":           state.get("mode", "notes"),
        "active_conv_id": state.get("active_conv_id", None),
        "topic_name":     state.get("topic_name", ""),
        "topic_set":      state.get("topic_set", False),
    }
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[storage] Could not save session: {e}")


def load_session() -> dict:
    """
    Load saved session from disk.
    Returns empty defaults if no save file exists yet.
    """
    if not os.path.exists(SAVE_FILE):
        return {}
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[storage] Could not load session: {e}")
        return {}


def clear_session():
    """Delete the save file completely."""
    if os.path.exists(SAVE_FILE):
        try:
            os.remove(SAVE_FILE)
        except Exception as e:
            print(f"[storage] Could not clear session: {e}")

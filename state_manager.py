import json
import os
import glob
from datetime import datetime
from config import STATE_FILE, PROJECT_DIR

ARCHIVE_DIR = os.path.join(PROJECT_DIR, "archives")

def load_system_state() -> dict:
    """Checks the permanent file-system database for the previously captured month's active roster states."""
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Persistent state database corrupted or unreadable. Booting fresh instance. ({e})")
            
    return {"main_list": [], "wait_list": [], "current_date": "", "other_details": ""}

def save_system_state(data: dict):
    """
    Commits modified state data back to persistent JSON memory.
    Maintains a rolling 3-month archive in the 'archives' directory.
    """
    # 1. Save latest state for immediate next-run reference
    try:
        with open(STATE_FILE, 'w') as f:
            json.dump(data, f, indent=4)
        print("[+] Operation cleanly audited and committed to system_state.json")
    except Exception as e:
        print(f"Error: Database Write Failure! Memory could not be saved persistently: {e}")
        return

    # 2. Procedural Archival Logic
    if not os.path.exists(ARCHIVE_DIR):
        os.makedirs(ARCHIVE_DIR)
    
    # Generate timestamped archive name for unique tracking
    timestamp = datetime.now().strftime("%Y_%m_%d_%H%M%S")
    archive_path = os.path.join(ARCHIVE_DIR, f"state_archive_{timestamp}.json")
    
    try:
        with open(archive_path, 'w') as f:
            json.dump(data, f, indent=4)
        print(f"[*] Monthly Archive Created: {os.path.basename(archive_path)}")
    except Exception as e:
        print(f"Warning: System could not write archive snapshot: {e}")

    # 3. Rolling Retention Pruning (Keep last 3 months)
    archives = sorted(glob.glob(os.path.join(ARCHIVE_DIR, "state_archive_*.json")))
    if len(archives) > 3:
        for old_archive in archives[:-3]:
            try:
                os.remove(old_archive)
                print(f"[-] Pruned legacy archive: {os.path.basename(old_archive)}")
            except Exception:
                pass


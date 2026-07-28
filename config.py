import os
import string

# Application Scale Rules (Requested natively by Admin)
VALID_FLATS = [str(i) for i in range(1, 65)]  # Exact flats allowed: 1 through 64
VALID_SLOTS = list(string.ascii_uppercase)     # Exact slots allowed: single capitalized chars A-Z

# Permanent Memory Routing
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(PROJECT_DIR, "system_state.json")

def is_valid_flat(flat_no: str) -> bool:
    """Verifies if a target flat is numerically between 1 and 64, regardless of formatting/padding."""
    try:
        clean_flat = ''.join(filter(str.isdigit, str(flat_no)))
        if not clean_flat: return False
        val = int(clean_flat)
        return 1 <= val <= 64
    except ValueError:
        return False


def is_valid_slot(slot_name: str) -> bool:
    """Verifies if the allocated slot is a single formal uppercase token A-Z."""
    clean_slot = str(slot_name).strip().upper()
    return clean_slot in VALID_SLOTS

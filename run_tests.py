import sys
import os
import unittest
import json
import glob
import time
from unittest.mock import MagicMock

# Ensure imports work from the current directory
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import is_valid_flat, is_valid_slot
from state_manager import save_system_state, load_system_state, ARCHIVE_DIR, STATE_FILE
from rollover_logic import roll_lists, _add_serial_numbers
from llm_processor import AdminInstruction, FlatAddition

class TestPipeline(unittest.TestCase):

    def setUp(self):
        # Cleanup archives and state before each test
        if os.path.exists(STATE_FILE): os.remove(STATE_FILE)
        if os.path.exists(ARCHIVE_DIR):
            for f in os.listdir(ARCHIVE_DIR):
                try:
                    os.remove(os.path.join(ARCHIVE_DIR, f))
                except:
                    pass

    def test_flat_validation(self):
        """TC-03: Boundary & Validation (Flats)"""
        self.assertTrue(is_valid_flat("4"))
        self.assertTrue(is_valid_flat("04"))
        self.assertTrue(is_valid_flat("64"))
        self.assertFalse(is_valid_flat("65"))
        self.assertFalse(is_valid_flat("abc"))
        self.assertFalse(is_valid_flat(""))

    def test_slot_validation(self):
        """TC-03: Boundary & Validation (Slots)"""
        self.assertTrue(is_valid_slot("A"))
        self.assertTrue(is_valid_slot("Z"))
        self.assertFalse(is_valid_slot("A1"))
        self.assertFalse(is_valid_slot("aa"))

    def test_archival_rolling_limit(self):
        """TC-04: Persistence & Archival (Last 3 months)"""
        test_data = {"main_list": [], "wait_list": [], "current_date": "Test"}
        # Save 5 times with small delay to ensure unique timestamps
        for _ in range(5):
            save_system_state(test_data)
            time.sleep(1.1) 
        
        archives = glob.glob(os.path.join(ARCHIVE_DIR, "state_archive_*.json"))
        self.assertEqual(len(archives), 3, f"Should only keep the last 3 archives. Found: {len(archives)}")

    def test_sn_reindexing(self):
        """TC-02.3: SN Re-indexing (1 to N)"""
        data = [{"NAME": "Alice"}, {"NAME": "Bob"}]
        indexed = _add_serial_numbers(data)
        self.assertEqual(indexed[0]["S. N."], "1")
        self.assertEqual(indexed[1]["S. N."], "2")
        self.assertEqual(list(indexed[0].keys())[0], "S. N.", "S. N. should be the first column")

    def test_roll_logic_additions(self):
        """TC-02: Structural Rollover Logic (Additions)"""
        initial_data = {
            "main_list": [{"ALLOTED TO FLAT NO.": "1", "NAME": "User 1", "PARKING SLOT": "A"}],
            "wait_list": [{"FLAT NO.": "10", "NAME": "User 10"}],
            "current_date": "March 2026"
        }
        # Addition should go to waitlist
        instr = AdminInstruction(
            roll_count=0, 
            additions=[FlatAddition(flat_no="55", name="Mark", car_make="Tesla")]
        )
        result, report = roll_lists(initial_data, instr)
        self.assertEqual(len(result["wait_list"]), 2)
        # Check if 55 was added to waitlist (second position)
        self.assertEqual(result["wait_list"][1]["FLAT NO."], "55")
        self.assertIn("55", report["additions"]["success"])

    def test_roll_logic_withdrawals(self):
        """TC-02.2: Structural Rollover Logic (Withdrawals)"""
        initial_data = {
            "main_list": [{"ALLOTED TO FLAT NO.": "1", "NAME": "User 1", "PARKING SLOT": "A"}],
            "wait_list": [
                {"FLAT NO.": "10", "NAME": "User 10"},
                {"FLAT NO.": "12", "NAME": "User 12"}
            ],
            "current_date": "March 2026"
        }
        # Withdraw Flat 10
        instr = AdminInstruction(roll_count=0, withdrawals=["10"])
        result, report = roll_lists(initial_data, instr)
        self.assertEqual(len(result["wait_list"]), 1)
        self.assertEqual(result["wait_list"][0]["FLAT NO."], "12")
        self.assertIn("10", report["withdrawals"]["success"])


    def test_roll_logic_rollover(self):
        """TC-02.4: Structural Rollover Logic (Full Rollover Mapping)"""
        initial_data = {
            "main_list": [
                {"ALLOTED TO FLAT NO.": "1", "NAME": "User 1", "PARKING SLOT": "A", "CAR": "Audi"}
            ],
            "wait_list": [
                {"FLAT NO.": "10", "NAME": "User 10", "CAR": "BMW"}
            ],
            "current_date": "March 2026"
        }
        # Roll 1 slot
        instr = AdminInstruction(roll_count=1)
        result, report = roll_lists(initial_data, instr)
        
        # 1. Check if Flat 10 moved to Main List under "ALLOTED TO FLAT NO."
        self.assertEqual(result["main_list"][0]["ALLOTED TO FLAT NO."], "10")
        
        # 2. Check if Flat 1 moved to Wait List under "FLAT NO."
        self.assertEqual(len(result["wait_list"]), 1)
        self.assertEqual(result["wait_list"][0]["FLAT NO."], "1")
        self.assertEqual(result["wait_list"][0]["CAR"], "Audi")
        self.assertIn("moved from the main list", result["wait_list"][0].get("Remarks", "").lower())
        
        self.assertEqual(report["rotations"], 1)

if __name__ == '__main__':

    unittest.main()

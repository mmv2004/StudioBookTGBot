import os
import unittest
from unittest.mock import patch

with patch.dict(os.environ, BOT_TOKEN="offline", ADMIN_IDS="1", DB_PASSWORD="offline"):
    import utils


class Schedule(unittest.TestCase):
    def test_bad_interval(self):
        for step in (0, -5):
            with self.assertRaises(ValueError):
                utils.get_time_slots(9, 10, step)

    def test_half_hours(self):
        self.assertEqual(utils.get_time_slots(9, 10, 30), ["09:00", "09:30"])

    def test_closed(self):
        self.assertEqual(utils.get_time_slots(9, 9), [])


if __name__ == "__main__":
    unittest.main()

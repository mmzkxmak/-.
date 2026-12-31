"""Checks that the generated declarations still match the measured CSVs."""
from __future__ import annotations

import csv
import os
import unittest

from engine.generated import DATABASE_EVENTS, EVENT_NAMES, MANAGERS, MESSAGE_NAMES, OWNED_BY
from engine.generated.events import DISPATCHED, EVENT_STATS, LISTENED
from engine.generated.messages import DEFINED_COUNT, MESSAGE_INFO
from engine.replay import run

STUDY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mnara_extraction", "study")


def read_csv(name: str) -> list[dict]:
    with open(os.path.join(STUDY, name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


@unittest.skipUnless(os.path.isfile(os.path.join(STUDY, "net_messages.csv")), "study outputs not present")
class GeneratedMapTests(unittest.TestCase):
    def test_messages_match_csv(self):
        rows = read_csv("net_messages.csv")
        self.assertEqual(len(MESSAGE_NAMES), len(rows))
        self.assertEqual(set(MESSAGE_NAMES), {row["message"] for row in rows})
        self.assertEqual(DEFINED_COUNT, sum(1 for row in rows if row["defined_in"]))
        for row in rows[:50]:
            self.assertEqual(MESSAGE_INFO[row["message"]][1], int(row["handler_count"]))

    def test_events_match_csv(self):
        rows = read_csv("events.csv")
        self.assertEqual(len(EVENT_NAMES), len(rows))
        self.assertEqual(set(EVENT_NAMES), {row["event"] for row in rows})
        self.assertEqual(len(LISTENED), sum(1 for row in rows if int(row["listeners"])))
        self.assertEqual(len(DISPATCHED), sum(1 for row in rows if int(row["dispatchers"])))
        self.assertEqual(
            len(DATABASE_EVENTS),
            sum(1 for row in rows if row["event"].startswith("EventConstants.DATABASE_")),
        )

    def test_managers_match_csv(self):
        rows = read_csv("config_map.csv")
        self.assertEqual(len(OWNED_BY), len(rows))
        self.assertEqual(set(OWNED_BY), {row["config"] for row in rows})
        for row in rows:
            self.assertIn(row["config"], MANAGERS[row["config_manager"]])
            self.assertEqual(OWNED_BY[row["config"]], row["config_manager"])


@unittest.skipUnless(os.path.isfile(os.path.join(STUDY, "net_messages.csv")), "study outputs not present")
class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stats = run()

    def test_every_message_reached_a_handler(self):
        self.assertEqual(self.stats["dispatched"], self.stats["messages"])
        self.assertEqual(self.stats["dispatch_errors"], [])
        self.assertEqual(self.stats["unknown"], 0)

    def test_no_failed_deliveries(self):
        self.assertEqual(self.stats["failed_deliveries"], 0)

    def test_every_listened_event_was_delivered(self):
        self.assertEqual(self.stats["deliveries"], self.stats["listened"])

    def test_every_config_table_has_an_owner(self):
        self.assertEqual(self.stats["config_owners_missing"], 0)
        self.assertEqual(self.stats["tables"], 25)

    def test_replay_is_fast(self):
        self.assertLess(self.stats["elapsed_ms"], 5000)


if __name__ == "__main__":
    unittest.main(verbosity=2)

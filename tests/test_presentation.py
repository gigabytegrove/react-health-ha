from pathlib import Path
import sys
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / "custom_components/react_health"
    ),
)

from presentation import (
    MEDICAL_DISCLAIMER,
    SHORT_NOTICE,
    NOTICE_VERSION,
    NOTICE_KEY,
    ahi_level,
    format_duration,
    format_report_date,
    notice_accepted,
    therapy_summary,
)


class Entry:
    def __init__(self, data=None, options=None):
        self.data = data or {}
        self.options = options or {}


class PresentationTests(unittest.TestCase):
    def test_ahi_bands(self):
        for reading, expected in (
            (0, "Low"),
            (2.9, "Low"),
            (5, "Moderate"),
            (15, "High"),
            (30, "Very high"),
        ):
            self.assertEqual(ahi_level(reading), expected)

    def test_invalid_readings(self):
        for reading in (
            None, True, -1, "5", float("nan"),
            float("inf"), 10**1000,
        ):
            self.assertIsNone(ahi_level(reading))
            self.assertIsNone(format_duration(reading))

    def test_duration(self):
        self.assertEqual(format_duration(444), "7 hr 24 min")
        self.assertEqual(format_duration(0), "0 hr 00 min")
        self.assertEqual(format_duration(479.6), "8 hr 00 min")

    def test_date(self):
        self.assertEqual(
            format_report_date("2026-12-03"),
            "12-03-2026",
        )

        self.assertIsNone(format_report_date("2026-02-30"))

    def test_summary(self):
        summary = therapy_summary(2.9)
        self.assertIn("Low", summary)
        self.assertIn("Always consult your physician", summary)
        self.assertLess(len(summary), 256)

    def test_notice(self):
        self.assertIn("will never replace", MEDICAL_DISCLAIMER)
        self.assertIn("Always consult your physician", SHORT_NOTICE)
        self.assertLess(len(SHORT_NOTICE), 256)

    def test_acknowledgment(self):
        self.assertFalse(notice_accepted(Entry()))

        self.assertTrue(notice_accepted(
            Entry(data={NOTICE_KEY: NOTICE_VERSION})
        ))

        self.assertTrue(notice_accepted(
            Entry(options={NOTICE_KEY: NOTICE_VERSION})
        ))

        self.assertFalse(notice_accepted(
            Entry(options={NOTICE_KEY: NOTICE_VERSION - 1})
        ))

    def test_bundled_card_notice(self):
        card = (
            Path(__file__).resolve().parents[1]
            / "custom_components/react_health/frontend/therapy-card.js"
        ).read_text()

        self.assertIn("Important medical disclaimer", card)
        self.assertIn("Always consult your physician", card)
        self.assertNotIn("__MEDICAL_DISCLAIMER__", card)


if __name__ == "__main__":
    unittest.main()

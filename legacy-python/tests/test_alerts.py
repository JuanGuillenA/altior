import unittest
from datetime import datetime, timedelta, timezone
from altior.alerts import AlertLevel, evaluate_alert, format_remaining

class AlertTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 10, 20, 12, tzinfo=timezone.utc)
    def test_overdue_is_red_and_blinks(self):
        a = evaluate_alert(self.now - timedelta(minutes=1), now=self.now)
        self.assertEqual(a.level, AlertLevel.OVERDUE); self.assertTrue(a.blink); self.assertTrue(a.color)
    def test_urgent_within_24_hours(self):
        a = evaluate_alert(self.now + timedelta(hours=5), now=self.now)
        self.assertEqual(a.level, AlertLevel.URGENT); self.assertTrue(a.blink)
    def test_soon_within_three_days(self):
        a = evaluate_alert(self.now + timedelta(days=2), now=self.now)
        self.assertEqual(a.level, AlertLevel.SOON); self.assertFalse(a.blink)
    def test_upcoming(self):
        self.assertEqual(evaluate_alert(self.now + timedelta(days=5), now=self.now).level, AlertLevel.UPCOMING)
    def test_completed_overrides_due(self):
        self.assertEqual(evaluate_alert(self.now - timedelta(days=1), now=self.now, completed=True).level, AlertLevel.COMPLETED)
    def test_missing_date(self):
        self.assertEqual(evaluate_alert(None, now=self.now).level, AlertLevel.NO_DUE_DATE)
    def test_remaining_text(self):
        self.assertEqual(format_remaining(evaluate_alert(self.now + timedelta(hours=2), now=self.now)), 'Faltan 2 h 0 min')

if __name__ == '__main__': unittest.main()

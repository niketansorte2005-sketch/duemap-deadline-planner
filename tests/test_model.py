import unittest
from datetime import datetime, date, time, timedelta
from duemap.model import Task, instant, zone, wall

def task(id="t",kind="timed",due="2027-02-03T18:30:00+05:30",tz="",minutes=60,priority=2,done=False):
    return Task.parse(dict(id=id,title=f"Task {id}",category="College",kind=kind,due=due,zone=tz,minutes=minutes,priority=priority),done)
class ModelTests(unittest.TestCase):
    def test_timed_offset_normalized(self):
        t=task();self.assertEqual(t.due,"2027-02-03T13:00:00+00:00")
        self.assertEqual(t.bounds()[0],instant("2027-02-03T13:00:00Z"))
    def test_naive_time_rejected(self):
        with self.assertRaisesRegex(ValueError,"offset"):task(due="2027-02-03T18:30:00")
    def test_date_three_distinct_states(self):
        t=task(kind="date",due="2027-02-03",tz="Asia/Kolkata")
        self.assertEqual(t.state(instant("2027-02-02T23:59:00+05:30")),"upcoming")
        self.assertEqual(t.state(instant("2027-02-03T00:00:00+05:30")),"verify_today")
        self.assertEqual(t.state(instant("2027-02-04T00:00:00+05:30")),"overdue")
    def test_date_requires_zone(self):
        with self.assertRaisesRegex(ValueError,"timezone"):task(kind="date",due="2027-02-03")
    def test_unknown_cannot_hide_date(self):
        with self.assertRaisesRegex(ValueError,"blank"):task(kind="unknown")
        t=task(kind="unknown",due="")
        self.assertEqual(t.state(instant("2027-02-01T10:00:00Z")),"confirm_date")
    def test_done_overrides_cutoff(self):
        self.assertEqual(task(done=True).state(instant("2027-03-01T10:00:00Z")),"done")
    def test_reject_invalid_fields(self):
        for kw in ({"id":"bad id"},{"minutes":0},{"minutes":10081},{"priority":4},{"kind":"??"},{"due":"nope"}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):task(**kw)
    def test_dst_gap_and_repeat(self):
        tz=zone("America/New_York")
        with self.assertRaisesRegex(ValueError,"does not exist"):wall(date(2027,3,14),time(2,30),tz)
        self.assertEqual(wall(date(2027,11,7),time(1,30),tz),instant("2027-11-07T05:30:00Z"))
    def test_date_boundary_in_different_zone(self):
        t=task(kind="date",due="2027-02-03",tz="America/New_York")
        self.assertEqual(t.bounds()[0],instant("2027-02-03T05:00:00Z"))

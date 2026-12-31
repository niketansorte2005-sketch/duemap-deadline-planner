import unittest
import random
from datetime import timedelta
from duemap.model import instant
from duemap.planner import work_plan
from test_model import task

NOW=instant("2027-02-01T17:30:00+05:30")
class PlannerTests(unittest.TestCase):
    def plan(self,tasks,**kw):
        return work_plan(tasks,NOW,days=kw.pop("days",7),**kw).as_dict()
    def record(self,p,id):return next(r for r in p["tasks"] if r["id"]==id)
    def test_timed_cutoff_not_overrun(self):
        t=task(due="2027-02-01T18:30:00+05:30",minutes=60)
        p=self.plan([t]);r=self.record(p,"t")
        self.assertEqual((r["planned"],r["remaining"],r["classification"]),(30,30,"capacity_risk"))
        self.assertEqual(p["sessions"][0]["end"][:16],"2027-02-01T18:30")
    def test_date_only_finish_previous_day(self):
        t=task(kind="date",due="2027-02-02",tz="Asia/Kolkata",minutes=180)
        p=self.plan([t],minutes=90)
        self.assertEqual(self.record(p,"t")["planned"],90)
        self.assertTrue(all(s["day"]=="2027-02-01" for s in p["sessions"]))
    def test_today_does_not_invent_cutoff(self):
        t=task(kind="date",due="2027-02-01",tz="Asia/Kolkata")
        p=self.plan([t]);self.assertEqual(self.record(p,"t")["classification"],"verify_today")
        self.assertEqual(p["sessions"],[])
    def test_earliest_deadline_then_priority(self):
        a=task("a",due="2027-02-02T19:00:00+05:30",priority=1)
        b=task("b",due="2027-02-01T20:00:00+05:30",priority=3)
        c=task("c",due="2027-02-01T20:00:00+05:30",priority=1)
        p=self.plan([a,b,c]); self.assertEqual([s["task_id"] for s in p["sessions"]][:2],["c","b"])
    def test_dont_plan_done_unknown_or_overdue(self):
        p=self.plan([task("done",done=True),task("unknown",kind="unknown",due=""),
                     task("past",due="2027-01-30T13:00:00Z")])
        self.assertEqual(p["sessions"],[])
        self.assertEqual({r["classification"] for r in p["tasks"]},{"done","overdue","confirm_date"})
    def test_later_horizon_distinct(self):
        p=self.plan([task(due="2027-02-20T20:00:00+05:30",minutes=1000)],days=1,minutes=90)
        self.assertEqual(self.record(p,"t")["classification"],"beyond_horizon")
    def test_today_truncated(self):
        p=work_plan([task()],instant("2027-02-01T18:45:30+05:30"),days=1,minutes=90).as_dict()
        self.assertEqual(p["slots"][0]["available"],44)
        self.assertEqual(p["sessions"][0]["start"][11:19],"18:45:30")
    def test_weekends_skipped(self):
        p=self.plan([task(due="2027-02-20T20:00:00+05:30",minutes=1000)],skip_weekends=True)
        self.assertEqual([s["available"] for s in p["slots"]][-2:],[0,0])
    def test_sat_sun_start(self):
        p=work_plan([task(due="2027-02-20T20:00:00+05:30")],instant("2027-02-06T12:00:00Z"),
                    days=2,skip_weekends=True).as_dict()
        self.assertEqual(p["totals"]["available_minutes"],0)
    def test_dst_missing_window_warns(self):
        t=task(due="2027-03-20T00:00:00Z")
        p=work_plan([t],instant("2027-03-14T00:00:00-05:00"),timezone="America/New_York",
                    start="02:30",days=1).as_dict()
        self.assertEqual(p["slots"][0]["available"],0)
        self.assertTrue(p["warnings"])
    def test_cross_midnight_rejected(self):
        with self.assertRaisesRegex(ValueError,"midnight"):self.plan([task()],start="23:30",minutes=60)
    def test_randomized_capacity_and_cutoff_invariants(self):
        rng=random.Random(42)
        for _ in range(30):
            tasks=[task(str(i),due=(NOW+timedelta(hours=rng.randint(1,160))).isoformat(),
                        minutes=rng.randint(1,300),priority=rng.randint(1,3)) for i in range(12)]
            p=self.plan(tasks,minutes=rng.randint(15,180))
            byid={t.id:t for t in tasks}
            previous=NOW
            for s in p["sessions"]:
                start,end=instant(s["start"]),instant(s["end"])
                self.assertGreaterEqual(start,previous); self.assertLessEqual(end,byid[s["task_id"]].bounds()[0])
                self.assertEqual(int((end-start).total_seconds()/60),s["minutes"]); previous=end
            for s in p["slots"]:self.assertLessEqual(s["planned"],s["available"])
            for t in p["tasks"]:self.assertEqual(t["planned"]+t["remaining"],t["estimate"])

import os
import unittest

from app import workflow as w
from app.domain import connect, init


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "Postgres test database not configured")
class PostgresTests(unittest.TestCase):
    def test_workflow_persists_across_connections(self):
        url = os.environ["TEST_DATABASE_URL"]
        init(url)
        brief = {"type": "Webinar", "program": "Online MBA", "title": "MBA Information Session",
                 "date": "2027-01-14", "time": "17:00", "audience": "Working professionals",
                 "goal": 120, "budget": 4000}
        with connect(url) as db:
            db.execute("BEGIN IMMEDIATE")
            plan = w.create(db, "marketing", brief)
            plan = w.approve_plan(db, "marketing", plan["id"])
            for asset in plan["assets"]:
                plan = w.approve_asset(db, "marketing", plan["id"], asset["id"])
            plan = w.launch(db, "marketing", plan["id"], True)
        from app.domain import get_plan
        with connect(url) as db:
            saved = get_plan(db, plan["id"])
            self.assertEqual(saved["status"], "launched")
            self.assertTrue(saved["audit"])
            self.assertTrue(all(a["approved"] for a in saved["assets"]))

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import workflow as w
from app.domain import connect, init, check_asset, TemplateGenerator, validate_brief

BRIEF = {"type": "Webinar", "program": "Online MBA", "title": "MBA Information Session",
         "date": "2027-01-14", "time": "17:00", "audience": "Working professionals",
         "goal": 120, "budget": 4000}

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.temp.name) / "test.sqlite")
        init(self.path)
        self.db = connect(self.path)
        self.env = patch.dict("os.environ", {"GENERATOR": "template"})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.db.close()
        self.temp.cleanup()

    def create(self):
        return w.create(self.db, "marketing", BRIEF)

    def draft(self):
        p = self.create()
        return w.approve_plan(self.db, "marketing", p["id"])

    def test_brief_validation(self):
        with self.assertRaises(ValueError):
            validate_brief({**BRIEF, "goal": 0})
        with self.assertRaises(ValueError):
            validate_brief({**BRIEF, "date": "bad"})

    def test_advisor_cannot_create_or_approve(self):
        with self.assertRaises(PermissionError):
            w.create(self.db, "advisor", BRIEF)
        p = self.create()
        with self.assertRaises(PermissionError):
            w.approve_plan(self.db, "advisor", p["id"])

    def test_six_options_and_persistence(self):
        p = self.create()
        self.assertEqual(len(p["options"]), 6)
        self.db.commit()
        with connect(self.path) as other:
            self.assertEqual(other.execute("SELECT COUNT(*) FROM plans").fetchone()[0], 1)

    def test_budget_cap(self):
        p = self.create()
        p["options"][0]["budget"] = 5000
        with self.assertRaises(ValueError):
            w.save_options(self.db, "marketing", p["id"], p["options"])

    def test_no_empty_selection(self):
        p = self.create()
        for o in p["options"]:
            o["selected"] = False
        w.save_options(self.db, "marketing", p["id"], p["options"])
        with self.assertRaises(ValueError):
            w.approve_plan(self.db, "marketing", p["id"])

    def test_google_limits(self):
        a = {"kind": "ad", "channel": "google", "content": {"headline": "x"*31, "description": "x"*91}}
        self.assertEqual(len(check_asset(a)), 2)
        a["content"] = {"headline": "x"*30, "description": "x"*90}
        self.assertEqual(check_asset(a), [])

    def test_outcome_promises_blocked(self):
        for phrase in ["Guaranteed admission", "We guarantee your admission", "You will be admitted",
                       "100% employment", "Guaranteed job"]:
            a = {"kind": "ad", "channel": "meta", "content": {"headline": phrase, "description": "Join us"}}
            self.assertTrue(check_asset(a), phrase)

    def test_consent_required(self):
        a = {"kind": "form", "content": {"emailConsent": False, "consentText": "Yes"}}
        self.assertTrue(check_asset(a))
        a["content"] = {"emailConsent": True, "consentText": ""}
        self.assertTrue(check_asset(a))

    def test_form_requires_email_field_even_with_consent(self):
        a = {"kind": "form", "content": {"fields": ["Full name"], "emailConsent": True, "consentText": "I agree."}}
        self.assertTrue(check_asset(a))

    def test_invalid_asset_cannot_be_approved(self):
        p = self.draft()
        a = p["assets"][0]
        w.edit_asset(self.db, "marketing", p["id"], a["id"], {"headline": "x"*31, "description": "Join"})
        with self.assertRaises(ValueError):
            w.approve_asset(self.db, "marketing", p["id"], a["id"])

    def test_edit_resets_approval_and_logs(self):
        p = self.draft()
        a = p["assets"][0]
        w.approve_asset(self.db, "marketing", p["id"], a["id"])
        p = w.edit_asset(self.db, "marketing", p["id"], a["id"], {"headline": "Explore MBA", "description": "Join us"})
        self.assertFalse(p["assets"][0]["approved"])
        self.assertEqual(p["audit"][0]["action"], "asset.edited")
        self.assertEqual(p["audit"][0]["user"], "marketing@example.edu")
        self.assertTrue(p["audit"][0]["time"])

    def test_launch_requires_all_approvals_and_confirmation(self):
        p = self.draft()
        with self.assertRaises(ValueError):
            w.launch(self.db, "marketing", p["id"], True)
        for a in p["assets"]:
            w.approve_asset(self.db, "marketing", p["id"], a["id"])
        with self.assertRaises(ValueError):
            w.launch(self.db, "marketing", p["id"], False)
        result = w.launch(self.db, "marketing", p["id"], True)
        self.assertEqual(result["status"], "launched")
        self.assertEqual(result["audit"][0]["action"], "campaign.launched")
        with self.assertRaises(ValueError):
            w.launch(self.db, "marketing", p["id"], True)

    def test_advisor_cannot_edit_approve_or_launch(self):
        p = self.draft()
        for fn, args in [(w.edit_asset, ({},)), (w.approve_asset, ())]:
            with self.assertRaises(PermissionError):
                fn(self.db, "advisor", p["id"], p["assets"][0]["id"], *args)
        with self.assertRaises(PermissionError):
            w.launch(self.db, "advisor", p["id"], True)

    def test_regeneration_resets_approval(self):
        p = self.draft()
        aid = p["assets"][0]["id"]
        w.approve_asset(self.db, "marketing", p["id"], aid)
        p = w.edit_asset(self.db, "marketing", p["id"], aid, regenerate=True)
        self.assertFalse(p["assets"][0]["approved"])
        self.assertEqual(p["audit"][0]["action"], "asset.regenerated")

    def test_locked_brief_and_options(self):
        p = self.draft()
        with self.assertRaises(ValueError):
            w.update_brief(self.db, "marketing", p["id"], BRIEF)
        with self.assertRaises(ValueError):
            w.save_options(self.db, "marketing", p["id"], p["options"])

    def test_templates_include_all_asset_types(self):
        assets = TemplateGenerator().generate(BRIEF, ["google", "meta"])
        self.assertEqual([a["kind"] for a in assets], ["ad", "ad", "landing", "form"])
        self.assertTrue(all(not check_asset(a) for a in assets))

if __name__ == "__main__":
    unittest.main()

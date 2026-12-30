"""EDMO campaign planner domain and persistence."""
import json
import os
import re
import sqlite3
from datetime import datetime, timezone

CHANNELS = {
    "google": {"name": "Google Search", "cpr": 90.02, "basis": "2025 US education search lead benchmark", "source": "https://www.wordstream.com/blog/2025-google-ads-benchmarks", "reason": "Reach students actively searching for programs."},
    "meta": {"name": "Meta", "cpr": 28.22, "basis": "2025 US education Facebook lead benchmark", "source": "https://www.wordstream.com/blog/facebook-ads-benchmarks-2025", "reason": "Build awareness with relevant student communities."},
    "linkedin": {"name": "LinkedIn", "cpr": 45, "basis": "Illustrative planning assumption", "reason": "Reach working professionals exploring graduate study."},
    "retargeting": {"name": "Retargeting", "cpr": 20, "basis": "Illustrative planning assumption", "reason": "Reconnect with visitors who already showed interest."},
    "email": {"name": "Email", "cpr": 12, "basis": "Illustrative planning assumption", "reason": "Nurture opted-in prospects with a direct invitation."},
    "organic": {"name": "Organic social", "cpr": 16, "basis": "Illustrative planning assumption", "reason": "Invite the university community through owned channels."},
}

def now():
    return datetime.now(timezone.utc).isoformat()

def validate_brief(b):
    fields = ("type", "program", "title", "date", "time", "audience")
    if not isinstance(b, dict) or any(not isinstance(b.get(k), str) or not b[k].strip() or len(b[k]) > 160 for k in fields):
        raise ValueError("Complete all brief fields (maximum 160 characters each).")
    try:
        datetime.fromisoformat(b["date"] + "T" + b["time"])
        goal, budget = int(b["goal"]), float(b["budget"])
    except (ValueError, TypeError, KeyError):
        raise ValueError("Enter a valid date, time, goal and budget.")
    if not 1 <= goal <= 100000 or not 0 <= budget <= 10000000:
        raise ValueError("Goal or budget is outside the supported range.")
    return {**{k: b[k].strip() for k in fields}, "goal": goal, "budget": budget}

def recommendations(b):
    # Owned channels have no paid spend; estimates use a notional equivalent cost.
    weights = {"google": .4, "meta": .35, "linkedin": .25}
    return [{"channel": k, "budget": round(b["budget"] * weights.get(k, 0), 2),
             "cpr": v["cpr"], "selected": k in (("google", "linkedin") if any(t in b["audience"].lower() for t in ("professional", "working", "executive")) else ("google", "meta"))}
            for k, v in CHANNELS.items()]

def estimate(r):
    return int(r["budget"] // r["cpr"]) if r["budget"] else 0

class TemplateGenerator:
    """Single interface for all generated assets."""
    def generate(self, brief, channels, revision=0):
        title = brief["title"]
        program = brief["program"]
        assets = []
        for channel in channels:
            name = CHANNELS[channel]["name"]
            if channel == "google":
                content = {"headline": ("Explore " + program)[:30],
                           "description": ("Join Connected University for " + title + ". Register to attend.")[:90]}
            else:
                content = {"headline": ("Discover " + program)[:100],
                           "description": f"Join Connected University for {title}. Meet our community and explore {program}."}
            if revision % 2:
                content["description"] = ("Save your seat for " + title + " at Connected University.")[:90 if channel == "google" else 250]
            assets.append({"kind": "ad", "channel": channel, "label": name + " ad", "content": content})
        assets.append({"kind": "landing", "channel": "", "label": "Landing page",
                       "content": {"headline": title, "body": (f"Explore {program} at Connected University. Join us on {brief['date']} at {brief['time']}."
                                   if revision % 2 == 0 else
                                   f"Meet the {program} community at Connected University on {brief['date']} at {brief['time']}.")}})
        assets.append({"kind": "form", "channel": "", "label": "Registration form",
                       "content": {"fields": ["Full name", "Email"], "emailConsent": True,
                                   "consentText": ("I agree to receive email about this event." if revision % 2 == 0
                                                   else "I consent to event-related emails from Connected University.")}})
        return assets

def check_asset(a):
    c = a.get("content", {})
    if not isinstance(c, dict):
        return ["Asset content must be an object."]
    issues = []
    if a["kind"] in ("ad", "landing"):
        keys = ("headline", "description") if a["kind"] == "ad" else ("headline", "body")
        if any(not isinstance(c.get(k), str) or not c[k].strip() for k in keys):
            issues.append("Complete all copy fields.")
        if a.get("channel") == "google":
            if len(str(c.get("headline", ""))) > 30:
                issues.append("Google headline must be 30 characters or fewer.")
            if len(str(c.get("description", ""))) > 90:
                issues.append("Google description must be 90 characters or fewer.")
    if a["kind"] == "form":
        fields = c.get("fields")
        if not isinstance(fields, list) or not any(isinstance(f, str) and f.strip().lower() == "email" for f in fields):
            issues.append("Registration requires an email field.")
        if c.get("emailConsent") is not True or not isinstance(c.get("consentText"), str) or not c["consentText"].strip():
            issues.append("Registration requires an email-consent field and text.")
    text = " ".join(str(v) for v in c.values())
    if re.search(r"guarantee(?:d|s)?\s+(?:\w+\s+){0,2}(?:admission|acceptance|admit|job|employment|salary|outcomes?|success)|(?:assured|automatic|guaranteed)\s+(?:admission|acceptance|employment)|(?:you(?:'ll| will)|everyone will)\s+(?:get in|be admitted|be accepted|land a job)|(?:admission|acceptance|employment|job placement)\s+(?:is\s+)?guaranteed|100\s*%\s*(?:admission|acceptance|placement|employment)", text, re.I):
        issues.append("Copy must not promise admission or outcomes.")
    return issues

class Connection(sqlite3.Connection):
    """Commit or roll back and close when used as a context manager."""
    def __exit__(self, exc_type, exc, traceback):
        try:
            return super().__exit__(exc_type, exc, traceback)
        finally:
            self.close()

def connect(path):
    if str(path).startswith(("postgres://", "postgresql://")):
        from .postgres import Connection as PostgresConnection
        return PostgresConnection(path)
    db = sqlite3.connect(path, timeout=15, factory=Connection)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db

def init(path):
    if str(path).startswith(("postgres://", "postgresql://")):
        from .postgres import init as init_postgres
        return init_postgres(path)
    with connect(path) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS plans(id INTEGER PRIMARY KEY, brief TEXT NOT NULL, options TEXT NOT NULL,
          status TEXT NOT NULL, created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS assets(id INTEGER PRIMARY KEY, plan_id INTEGER NOT NULL REFERENCES plans(id),
          data TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0, revision INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, plan_id INTEGER REFERENCES plans(id),
          user TEXT NOT NULL, time TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, role TEXT NOT NULL, created TEXT NOT NULL, email TEXT NOT NULL DEFAULT '', auth_mode TEXT NOT NULL DEFAULT 'demo');
        """)
        session_columns = {row["name"] for row in db.execute("PRAGMA table_info(sessions)")}
        if "email" not in session_columns:
            db.execute("ALTER TABLE sessions ADD COLUMN email TEXT NOT NULL DEFAULT ''")
        if "auth_mode" not in session_columns:
            db.execute("ALTER TABLE sessions ADD COLUMN auth_mode TEXT NOT NULL DEFAULT 'demo'")

def dump(x):
    return json.dumps(x, ensure_ascii=False)

def log(db, plan_id, user, action, detail=""):
    db.execute("INSERT INTO audit(plan_id,user,time,action,detail) VALUES(?,?,?,?,?)",
               (plan_id, user if "@" in user else user + "@example.edu", now(), action, detail))

def get_plan(db, pid):
    p = db.execute("SELECT * FROM plans WHERE id=?", (pid,)).fetchone()
    if not p:
        raise LookupError("Plan not found.")
    assets = []
    for row in db.execute("SELECT * FROM assets WHERE plan_id=? ORDER BY id", (pid,)):
        a = json.loads(row["data"])
        a.update(id=row["id"], approved=bool(row["approved"]), revision=row["revision"])
        a["issues"] = check_asset(a)
        assets.append(a)
    brief = json.loads(p["brief"])
    options = json.loads(p["options"])
    segments = {
        "google": "Students searching for " + brief["program"],
        "meta": brief["audience"] + " on social platforms",
        "linkedin": "Professionals interested in " + brief["program"],
        "retargeting": "Previous visitors to program pages",
        "email": "Opted-in " + brief["audience"],
        "organic": "Connected University social followers",
    }
    for option in options:
        channel = option["channel"]
        if p["status"] == "planning":
            option["cpr"] = CHANNELS[channel]["cpr"]
        current = option["cpr"] == CHANNELS[channel]["cpr"]
        option["basis"] = CHANNELS[channel]["basis"] if current else "Historical planning assumption"
        option["source"] = CHANNELS[channel].get("source") if current else None
        option["audience"] = segments[channel]
        option["reason"] = CHANNELS[channel]["reason"] + " Promote the " + brief["type"].lower() + " for " + brief["program"] + "."
    return {"id": p["id"], "brief": brief, "options": options,
            "status": p["status"], "created": p["created"], "assets": assets,
            "audit": [dict(r) for r in db.execute("SELECT * FROM audit WHERE plan_id=? ORDER BY id DESC", (pid,))]}

"""Server-side workflow. All mutations pass through these gates."""
import json
import math
from .domain import (CHANNELS, validate_brief, recommendations, estimate, dump, now,
                     log, get_plan, check_asset)
from .generation import generator

def require_marketing(role):
    if role != "marketing":
        raise PermissionError("Only Marketing can access the campaign planner.")

def create(db, role, brief, actor=None):
    require_marketing(role)
    brief = validate_brief(brief)
    cur = db.execute("INSERT INTO plans(brief,options,status,created) VALUES(?,?,?,?)",
                     (dump(brief), dump(recommendations(brief)), "planning", now()))
    log(db, cur.lastrowid, actor or role, "brief.created")
    return get_plan(db, cur.lastrowid)

def update_brief(db, role, pid, brief, actor=None):
    require_marketing(role)
    p = get_plan(db, pid)
    if p["status"] != "planning":
        raise ValueError("Approved briefs cannot be changed.")
    brief = validate_brief(brief)
    db.execute("UPDATE plans SET brief=?, options=? WHERE id=?", (dump(brief), dump(recommendations(brief)), pid))
    log(db, pid, actor or role, "brief.edited")
    return get_plan(db, pid)

def save_options(db, role, pid, options, actor=None):
    require_marketing(role)
    p = get_plan(db, pid)
    if p["status"] != "planning":
        raise ValueError("Approved plans cannot be changed.")
    if not isinstance(options, list) or len(options) != len(CHANNELS):
        raise ValueError("Provide all channel options.")
    clean = []
    seen = set()
    for o in options:
        k = o.get("channel")
        if k not in CHANNELS or k in seen or type(o.get("selected")) is not bool:
            raise ValueError("Invalid channel selection.")
        seen.add(k)
        try:
            budget = float(o["budget"])
        except (KeyError, TypeError, ValueError):
            raise ValueError("Invalid channel budget.")
        if not math.isfinite(budget) or budget < 0:
            raise ValueError("Budgets must be nonnegative.")
        clean.append({"channel": k, "budget": round(budget, 2), "cpr": CHANNELS[k]["cpr"], "selected": o["selected"]})
    if sum(o["budget"] for o in clean if o["selected"]) > p["brief"]["budget"] + .001:
        raise ValueError("Selected budgets exceed the brief's paid budget.")
    db.execute("UPDATE plans SET options=? WHERE id=?", (dump(clean), pid))
    log(db, pid, actor or role, "options.edited")
    return get_plan(db, pid)

def approve_plan(db, role, pid, actor=None):
    require_marketing(role)
    p = get_plan(db, pid)
    if p["status"] != "planning":
        raise ValueError("Plan is already approved.")
    chosen = [o["channel"] for o in p["options"] if o["selected"]]
    if not chosen:
        raise ValueError("Select at least one channel.")
    if sum(o["budget"] for o in p["options"] if o["selected"]) > p["brief"]["budget"] + .001:
        raise ValueError("Selected budgets exceed the paid budget.")
    assets = generator().generate(p["brief"], chosen)
    for a in assets:
        db.execute("INSERT INTO assets(plan_id,data) VALUES(?,?)", (pid, dump(a)))
    db.execute("UPDATE plans SET status='drafting' WHERE id=?", (pid,))
    log(db, pid, actor or role, "plan.approved", ", ".join(chosen))
    return get_plan(db, pid)

def asset_for(db, pid, aid):
    p = get_plan(db, pid)
    if p["status"] != "drafting":
        raise ValueError("Assets can only change during drafting.")
    a = next((a for a in p["assets"] if a["id"] == aid), None)
    if not a:
        raise LookupError("Asset not found.")
    return p, a

def edit_asset(db, role, pid, aid, content=None, regenerate=False, actor=None):
    require_marketing(role)
    p, a = asset_for(db, pid, aid)
    if regenerate:
        channels = [o["channel"] for o in p["options"] if o["selected"]]
        fresh = generator().generate(p["brief"], channels, a["revision"] + 1)
        content = next(x["content"] for x in fresh if x["kind"] == a["kind"] and x["channel"] == a["channel"])
    if not isinstance(content, dict) or len(dump(content)) > 12000:
        raise ValueError("Invalid asset content.")
    data = {k: a[k] for k in ("kind", "channel", "label")}
    data["content"] = content
    db.execute("UPDATE assets SET data=?, approved=0, revision=revision+1 WHERE id=?", (dump(data), aid))
    log(db, pid, actor or role, "asset.regenerated" if regenerate else "asset.edited", a["label"])
    return get_plan(db, pid)

def approve_asset(db, role, pid, aid, actor=None):
    require_marketing(role)
    _, a = asset_for(db, pid, aid)
    issues = check_asset(a)
    if issues:
        raise ValueError(" ".join(issues))
    if a["approved"]:
        raise ValueError("Asset is already approved.")
    db.execute("UPDATE assets SET approved=1 WHERE id=?", (aid,))
    log(db, pid, actor or role, "asset.approved", a["label"])
    return get_plan(db, pid)

def launch(db, role, pid, confirm, actor=None):
    require_marketing(role)
    p = get_plan(db, pid)
    if confirm is not True:
        raise ValueError("Launch confirmation is required.")
    if p["status"] != "drafting" or not p["assets"]:
        raise ValueError("Plan is not ready to launch.")
    if any(not a["approved"] or check_asset(a) for a in p["assets"]):
        raise ValueError("Every asset must pass checks and be approved.")
    db.execute("UPDATE plans SET status='launched' WHERE id=?", (pid,))
    log(db, pid, actor or role, "campaign.launched", ", ".join(a["label"] for a in p["assets"]))
    return get_plan(db, pid)

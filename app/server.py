"""Small same-origin HTTP API and static file server."""
import json
import os
import secrets
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from . import workflow as w
from .domain import CHANNELS, connect, init, now, get_plan

STATIC = Path(__file__).parent / "static"
DB = os.getenv("DATABASE_PATH", "planner.sqlite")

class Handler(BaseHTTPRequestHandler):
    server_version = "CampaignPlanner/1"

    def respond(self, status, data, cookie=None, mime="application/json"):
        body = json.dumps(data).encode() if mime == "application/json" else data
        self.send_response(status)
        self.send_header("Content-Type", mime + ("; charset=utf-8" if mime.startswith("text/") or mime == "application/json" else ""))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def role(self, db):
        cookies = SimpleCookie()
        try:
            cookies.load(self.headers.get("Cookie", ""))
            token = cookies["planner_session"].value
        except (KeyError, ValueError):
            return None
        row = db.execute("SELECT role FROM sessions WHERE token=?", (token,)).fetchone()
        return row["role"] if row else None

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/app.js", "/style.css"):
            file, mime = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                          "/style.css": ("style.css", "text/css")}[path]
            self.respond(200, (STATIC / file).read_bytes(), mime=mime)
            return
        if path == "/health":
            self.respond(200, {"ok": True})
            return
        try:
            with connect(DB) as db:
                role = self.role(db)
                if path == "/api/session":
                    self.respond(200, {"role": role})
                    return
                w.require_marketing(role)
                if path == "/api/config":
                    self.respond(200, {"channels": CHANNELS})
                elif path == "/api/plans":
                    plans = [{"id": r["id"], "title": json.loads(r["brief"])["title"], "status": r["status"]}
                             for r in db.execute("SELECT * FROM plans ORDER BY id DESC")]
                    self.respond(200, plans)
                elif path.startswith("/api/plans/") and path.split("/")[-1].isdigit():
                    self.respond(200, get_plan(db, int(path.split("/")[-1])))
                else:
                    self.respond(404, {"error": "Not found."})
        except (PermissionError, LookupError, ValueError) as e:
            self.failure(e)

    def failure(self, e):
        self.respond(403 if isinstance(e, PermissionError) else 404 if isinstance(e, LookupError) else 400,
                     {"error": str(e)})

    def do_POST(self):
        path = urlparse(self.path).path
        # Browser writes must be same-origin. JSON also prevents simple cross-site form posts.
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).netloc != self.headers.get("Host"):
            self.respond(403, {"error": "Cross-origin request rejected."})
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 64000 or self.headers.get_content_type() != "application/json":
                raise ValueError("Expected a small JSON request.")
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError("Expected a JSON object.")
            with connect(DB) as db:
                db.execute("BEGIN IMMEDIATE")
                if path == "/api/login":
                    role = body.get("role")
                    if role not in ("marketing", "advisor"):
                        raise ValueError("Unknown demo role.")
                    expected = (os.getenv("DEMO_MARKETING_PASSWORD", os.getenv("DEMO_PASSWORD", "connected-demo"))
                                if role == "marketing" else os.getenv("DEMO_ADVISOR_PASSWORD", "advisor-demo"))
                    if not secrets.compare_digest(str(body.get("password", "")), expected):
                        raise PermissionError("Invalid demo password.")
                    token = secrets.token_urlsafe(32)
                    db.execute("INSERT INTO sessions VALUES(?,?,?)", (token, role, now()))
                    secure = "; Secure" if os.getenv("COOKIE_SECURE") == "1" else ""
                    self.respond(200, {"role": role}, "planner_session=" + token + "; HttpOnly; SameSite=Strict; Path=/" + secure)
                    return
                role = self.role(db)
                if path == "/api/logout":
                    cookies = SimpleCookie(self.headers.get("Cookie", ""))
                    if "planner_session" in cookies:
                        db.execute("DELETE FROM sessions WHERE token=?", (cookies["planner_session"].value,))
                    self.respond(200, {"ok": True}, "planner_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0")
                    return
                w.require_marketing(role)
                parts = path.strip("/").split("/")
                if path == "/api/plans":
                    result = w.create(db, role, body.get("brief"))
                elif len(parts) == 4 and parts[:2] == ["api", "plans"] and parts[2].isdigit():
                    pid, action = int(parts[2]), parts[3]
                    if action == "brief":
                        result = w.update_brief(db, role, pid, body.get("brief"))
                    elif action == "options":
                        result = w.save_options(db, role, pid, body.get("options"))
                    elif action == "approve":
                        result = w.approve_plan(db, role, pid)
                    elif action == "launch":
                        result = w.launch(db, role, pid, body.get("confirm"))
                    else:
                        raise LookupError("Action not found.")
                elif len(parts) == 6 and parts[:2] == ["api", "plans"] and parts[2].isdigit() and parts[3] == "assets" and parts[4].isdigit():
                    pid, aid, action = int(parts[2]), int(parts[4]), parts[5]
                    if action == "edit":
                        result = w.edit_asset(db, role, pid, aid, body.get("content"))
                    elif action == "regenerate":
                        result = w.edit_asset(db, role, pid, aid, regenerate=True)
                    elif action == "approve":
                        result = w.approve_asset(db, role, pid, aid)
                    else:
                        raise LookupError("Action not found.")
                else:
                    raise LookupError("Endpoint not found.")
                self.respond(200, result)
        except (PermissionError, LookupError, ValueError, TypeError) as e:
            self.failure(e)

def main():
    init(DB)
    port = int(os.getenv("PORT", "8000"))
    print(f"Campaign Planner listening on http://localhost:{port}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()

if __name__ == "__main__":
    main()

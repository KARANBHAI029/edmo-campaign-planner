"""Optional provisioned accounts. Passwords are stored as PBKDF2 hashes."""
import getpass
import hashlib
import hmac
import json
import os
import re
import secrets
import sys

ITERATIONS = 600_000
ROLES = {"marketing", "advisor"}

def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), ITERATIONS).hex()
    return f"pbkdf2_sha256${ITERATIONS}${salt}${digest}"

def verify_password(password, encoded):
    try:
        scheme, rounds, salt, expected = encoded.split("$")
        rounds = int(rounds)
        if scheme != "pbkdf2_sha256" or not 100_000 <= rounds <= 2_000_000:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), rounds).hex()
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, AttributeError):
        return False

def configured_accounts():
    raw = os.getenv("PLANNER_USERS_JSON", "").strip()
    if not raw:
        if os.getenv("REQUIRE_NAMED_ACCOUNTS") == "1":
            raise ValueError("PLANNER_USERS_JSON is required.")
        return {}
    rows = json.loads(raw)
    if not isinstance(rows, list) or not rows:
        raise ValueError("PLANNER_USERS_JSON must be a nonempty list.")
    result = {}
    for row in rows:
        email = str(row.get("email", "")).strip().lower()
        role = row.get("role")
        encoded = row.get("password_hash", "")
        if not re.fullmatch(r"[a-z0-9][a-z0-9._+-]*@example\.edu", email) or email in result or role not in ROLES:
            raise ValueError("Accounts need unique example.edu emails and valid roles.")
        parts = encoded.split("$") if isinstance(encoded, str) else []
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256" or not parts[1].isdigit() or not 100_000 <= int(parts[1]) <= 2_000_000 or len(parts[3]) != 64:
            raise ValueError("Account passwords must be PBKDF2 hashes.")
        result[email] = {"role": role, "password_hash": encoded}
    return result

if __name__ == "__main__":
    if sys.argv[1:] != ["hash-password"]:
        raise SystemExit("Usage: python -m app.accounts hash-password")
    password = getpass.getpass("Password: ")
    if not password or password != getpass.getpass("Confirm password: "):
        raise SystemExit("Passwords must be nonempty and match.")
    print(hash_password(password))

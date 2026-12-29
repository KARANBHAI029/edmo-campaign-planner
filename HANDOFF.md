# Project handoff

## Goal
Deliver the EDMO 360 Campaign Planner assignment by tomorrow. The assignment requests a GitHub repository link and deployed prototype.

## Completed
- Python HTTP API, SQLite persistence, browser workspace and responsive styling.
- Brief, six channel recommendations, budget editing, plan approval, editable and regenerable assets, validation, approvals, simulated launch and audit history.
- Server-side Marketing role enforcement and advisor denial.
- Offline template generator and optional environment-configured LLM adapter.
- 22 passing unit and HTTP integration tests using `python -m unittest discover -s tests -v`.
- Dockerfile, Render Blueprint, README with setup, architecture, data model, decisions and AI disclosure.

## Remaining
- Publish the project to a new GitHub repository. Local GitHub CLI authentication was invalid when checked.
- Deploy to a host with persistent storage. Render configuration uses a paid service and disk. No hosting account was available in this session.
- Verify the public HTTPS workflow and persistence, then share repository and deployment URLs with careers@goedmo.com through an appropriate submission channel. The original email says not to reply.
- Browser preview could not reach localhost from the in-app browser. HTTP integration tests passed; visually verify the UI on a local browser or deployed URL.

## Run
From the project root run `python -m app.server`, then open http://localhost:8000. Demo password is `connected-demo` unless configured. See README.md for deployment and limitations.

## Important files
- app/domain.py: validation, templates, schema, queries
- app/workflow.py: server-side state transitions
- app/server.py: HTTP routes and sessions
- app/generation.py: optional LLM adapter
- app/static/: browser UI
- tests/: workflow and HTTP tests
- render.yaml and Dockerfile: deployment

Do not modify or publish synced files under sources/. No actual campaign is sent. The shared demo password is not production identity security.

## Preview options
Open preview.html for a self-contained UI demo. Double-click start-preview.cmd for the real Windows server. The in-app browser cannot reach the isolated execution environment.

## Latest review
The server exposes a JSON API documented in README.md. Separate demo passwords are supported for Marketing and Advisor. The offline preview has no authentication server. External ad platforms are simulated. GitHub publication and a live deployment remain outstanding.

## Navigation and accounts
Step buttons, Back, an account menu and campaign activity logs are available. Named accounts can be provisioned through PLANNER_USERS_JSON with server-assigned roles. See README for deployment setup. Default preview remains a local demo.

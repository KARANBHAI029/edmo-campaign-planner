# EDMO 360 Campaign Planner

A small EDMO 360 prototype for turning an event brief into reviewed campaign assets and a simulated launch. All institution and account data is fictional.

## Quick preview

Open `preview.html` in any browser for a self-contained interactive UI demo. It uses browser storage and simulated API behavior. Select a role and enter without a password in the portable preview. To run the actual server-backed application on Windows, double-click `start-preview.cmd`. Keep its terminal window open.

After changing the UI, rebuild the portable preview with `python build_preview.py`.

## Local setup

Requires Python 3.10 or newer. No packages or API keys are needed.

```sh
python -m app.server
```

Open http://localhost:8000. Choose Marketing and enter the demo password `connected-demo`. Choose Admissions advisor with password `advisor-demo` to verify restricted access. Sign out to switch roles. The first run creates `planner.sqlite` in the working directory. Set `PORT` or `DATABASE_PATH` to override defaults.

Run the tests from the repository root

```sh
python -m unittest discover -s tests -v
```

## Walkthrough

1. Sign in as Marketing. The prefilled webinar brief can be edited. Generate options.
2. Compare six channels, adjust budgets within the paid budget cap, select channels, and approve the plan. Estimates round down budget divided by the channel's assumed cost per registration.
3. Review each ad, landing page and registration form. Edit or regenerate an asset, then approve it. Editing an approved asset resets its approval.
4. Review the launch, check the confirmation box and launch. The prototype records a simulated launch and lists the live assets.
5. Open Audit history for timestamped actions. Saved plans and approvals survive reloads and server restarts.

The cost inputs are planning estimates, not forecasts. See Recommendation data for sources and assumptions. Email and organic options start with zero paid spend and therefore zero estimated registrations under this simple cost model. Their budgets can be adjusted to represent an allocation if desired.

## Recommendation data

Google Search uses $90.02 and Meta uses $28.22 as starting cost estimates. These are education and instruction cost-per-lead figures from WordStream / LocaliQ’s 2025 US reports. The planner assumes one lead corresponds to one event registration for estimation purposes. The reports measure leads, and do not establish actual Connected University registration costs.

- [Google Ads 2025 benchmarks](https://www.wordstream.com/blog/2025-google-ads-benchmarks) covers 16,446 US search campaigns from April 2024 to March 2025.
- [Facebook Ads 2025 benchmarks](https://www.wordstream.com/blog/facebook-ads-benchmarks-2025) reports the lead objective using 726 US campaigns from April 2024 to June 2025. The publisher describes averages as medians.

LinkedIn, retargeting, email and organic costs remain illustrative assumptions. Channel selection uses audience rules and channel descriptions. Replace assumptions with institution-specific historical spend and verified registrations when available. No live advertising account is connected.

## Architecture

```text
Browser (HTML / CSS / JavaScript)
          | same-origin JSON + session cookie
Python HTTP server (app/server.py)
          | role check and workflow commands
Workflow (app/workflow.py) ---- Generator interface
          |                       | template (default, offline)
          |                       | optional LLM adapter
SQLite locally / PostgreSQL on Render (app/domain.py, app/postgres.py)
```

The server owns all state transitions. Marketing sessions can read and mutate plans. Advisor and anonymous sessions receive 403 for planner APIs. The server checks copy and consent on approval and rechecks every asset before launch. Approval and edit operations write audit records in the same database transaction. Writes are serialized with SQLite transactions or a PostgreSQL advisory lock.

## HTTP API

The browser calls the application’s own same-origin JSON API. No advertising platform credentials are needed for the simulated launch.

| Method | Route | Purpose |
| --- | --- | --- |
| POST | /api/login | Verify a demo role and password, issue session cookie |
| GET | /api/session | Return current role |
| POST | /api/logout | End the session |
| GET | /api/config | Read channel definitions as Marketing |
| GET, POST | /api/plans | List or create plans |
| GET | /api/plans/{id} | Read plan, assets and audit history |
| POST | /api/plans/{id}/brief | Update a planning brief |
| POST | /api/plans/{id}/options | Save selections and budgets |
| POST | /api/plans/{id}/approve | Approve plan and generate assets |
| POST | /api/plans/{id}/assets/{assetId}/edit | Edit an asset |
| POST | /api/plans/{id}/assets/{assetId}/regenerate | Regenerate an asset |
| POST | /api/plans/{id}/assets/{assetId}/approve | Approve a validated asset |
| POST | /api/plans/{id}/launch | Confirm simulated launch |

Planner routes require a Marketing session. The portable HTML preview uses a local simulation of this API. Use the Python server for server-side authorization and persistence tests.

## Data model

| Record | Contents |
| --- | --- |
| Plan | Brief, channel allocations, selected channels, status, creation time |
| Asset | Plan ID, type, channel, copy or form fields, approval flag, revision |
| Audit | Plan ID, fictional user email, UTC time, action and detail |
| Session | Random token, role, creation time |

Plan status moves from planning to drafting to launched. Briefs and options lock after plan approval. Asset validation covers Google headline and description limits, common admission and outcome promise phrases, and required email consent. The phrase checks are deliberately deterministic and cannot catch every possible claim. Human review remains necessary.

## Generation

`TemplateGenerator.generate(brief, channels, revision)` is the default offline implementation. An optional adapter uses the same interface. To enable it, set `GENERATOR=llm` and `LLM_API_KEY` in the server environment. The adapter uses a chat-completions-compatible endpoint. Optional `LLM_URL` and `LLM_MODEL` override the endpoint and model. Keys must never be committed. Using the adapter sends the fictional brief to the configured provider. Generated copy remains subject to server validation and approval.

## Accounts for a shared deployment

The default local mode provides two demonstration identities. For a shared deployment, provision individual accounts with server-assigned roles. Marketing accounts share access to campaigns. Advisor accounts cannot access planner routes. Audit entries record the signed-in email.

1. Generate a password hash for each account with `python -m app.accounts hash-password`. The command prompts privately for a password.
2. Set `PLANNER_USERS_JSON` in the host's secret environment settings to a JSON array shaped like the example below. Replace each placeholder with the generated hash.
3. Set `REQUIRE_NAMED_ACCOUNTS=1` and `COOKIE_SECURE=1` on the HTTPS host. The server refuses to start without configured accounts.

```json
[
  {"email": "planner@example.edu", "role": "marketing", "password_hash": "<generated hash>"},
  {"email": "advisor@example.edu", "role": "advisor", "password_hash": "<generated hash>"}
]
```

The assignment uses fictional example.edu identities. Do not commit password hashes or environment secrets. Accounts are provisioned by the host, and public signup is deliberately unavailable. Sessions expire after 12 hours. A production rollout should use an identity provider, rate limiting, account lifecycle controls and monitoring.

## Deployment

### Render and GitHub Actions

The repository includes a free Render web service and free PostgreSQL database in its Blueprint, plus GitHub Actions checks. Review [Render's free limits](https://render.com/docs/free) before provisioning. No paid resources are required by this Blueprint.

1. Push this repository to GitHub with `main` as the default branch. The CI workflow runs the Python tests and UI smoke test on pushes and pull requests.
2. Sign in at [Render](https://dashboard.render.com/), connect your GitHub account under Git Deployment Credentials, then select **New → Blueprint** and choose this repository and `main`.
3. Review that both the web service and PostgreSQL database say **Free** before applying the Blueprint. Render connects the database through the secret `DATABASE_URL` automatically. Review demo credentials before sharing the URL. For a shared deployment, configure named accounts as described above.
4. After deployment, open the HTTPS URL and verify sign-in, the full campaign flow and a page reload. The health endpoint is `/health`.
5. Future pushes to `main` run CI. Render's `autoDeployTrigger: checksPass` deploys after checks pass. Check the GitHub Actions and Render Events pages if a deployment fails.

PostgreSQL preserves campaign data across web service restarts and deploys. Free web services sleep after 15 minutes of inactivity and may take about a minute to wake. Free Render PostgreSQL expires after 30 days and is deleted after a further 14 days unless upgraded. Export data or migrate to a separately hosted database before expiry. The free setup is intended for assignment evaluation. See [Render deploys](https://render.com/docs/deploys), [Blueprint configuration](https://render.com/docs/blueprint-spec) and [free limits](https://render.com/docs/free).

The free web service cannot attach a disk. Do not use local SQLite there. For another PostgreSQL host, set `DATABASE_URL` in the host's secret settings and install `requirements.txt`. The database is initialized on startup. Existing SQLite data is not automatically migrated.

### Docker

```sh
docker build -t connected-planner .
docker run --rm -p 8000:8000 -v planner-data:/data connected-planner
```

For another host, run `python -m app.server`, set `PORT` and point `DATABASE_PATH` to a writable persistent volume. Set `COOKIE_SECURE=1` behind HTTPS. Use one instance with this SQLite configuration. Ephemeral filesystems will lose data.

## Decisions and limitations

- A small Python server and vanilla browser UI keep setup and review simple. SQLite supports local development and PostgreSQL supports the hosted demo.
- The demo uses two fixed accounts with separate role passwords for evaluation. The public defaults are `connected-demo` for Marketing and `advisor-demo` for Admissions advisor. The older `DEMO_PASSWORD` variable remains a Marketing-only fallback. For production, use an identity provider, rate limiting, stronger audit protection and a production server.
- Launch is simulated and never contacts advertising platforms. No real student data is collected.
- Next steps include identity-provider integration, richer claim review, channel-specific creative formats, calibrated estimates and a durable job queue for external integrations.

## AI assistance

OpenAI Codex assisted with interpreting the assignment, implementing the application, writing tests and drafting this README. Review the code and be prepared to explain the workflow, validation, persistence and security tradeoffs in the interview.

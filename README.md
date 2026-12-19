# Fitness Tracker · Group 2

A student workout partner app with private fitness tracking, opt-in discovery, invitations, reusable routines, and mutually accepted shared goals.

- **Repository:** https://github.com/rafissanch12345/fitness-tracker
- **Jira:** https://cs3338-group2.atlassian.net/browse/FIT
- **TestRail (group):** https://fitness.testrail.io
- **TestRail (latest UI retest):** https://rafaelsa.testrail.io/index.php?/reports/view/6
- **TestRail (Dec. 13 follow-up):** https://rafaelsa.testrail.io/index.php?/reports/view/4
- **Version:** 2.3 mobile/keyboard fixes and acceptance review. Measured Chrome checks passed at 320px, 390px and 1280px; [executed evidence and limits](docs/testing/mobile-keyboard-2026-12-15.md). Historical group failure reconciliation, independent milestone review and instructor confirmation of the fourth report allocation remain pending.
- **Email mode:** private local demo inbox. No real email is sent. Demo verification does not prove real mailbox ownership or current enrollment.

## Objectives
Help students keep consistent exercise records, find partners with compatible interests and recurring availability, and agree on shared weekly targets. Keep emails, routines, session details, and notes private in the app. This is a course review build with user-chosen targets, not a medical advice service.

## Features
- Exact `@calstatela.edu` registration, expiring single-use verification codes, login/logout, and revocable sessions.
- Profiles with goals, experience, interests, and up to 14 recurring availability slots in Pacific time.
- Discovery off by default; student search by name, interest and available day, with pagination.
- In-app partner invitations with send/accept/decline/cancel and duplicate/crossed-invite protection.
- Private workout and routine creation, editing and deletion; logging from a routine; history filters.
- Private weekly dashboard and personal minute targets.
- Shared weekly goals between accepted partners. A separate acceptance enables each person's weekly totals; notes and individual sessions stay private. Either member can archive or end the partnership to stop progress sharing.

## Download and run
Use **Code → Download ZIP** on GitHub and extract, or clone the repository. Open a terminal in the folder containing `serve.py`. Verified local runtime: Python 3.13.3.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python serve.py
```

Open **http://127.0.0.1:8080**. Keep the terminal running; Control+C stops it. Windows PowerShell activation is `.venv\Scripts\Activate.ps1` after `py -3.13 -m venv .venv` (not exercised in this review).

Create an account with a synthetic `@calstatela.edu` address and an independent 12–128 character password. **Do not use your school password.** Read its verification code in a second terminal, using the same environment/data-directory settings:

```sh
python -m flask --app src.app mail-preview --email demo@calstatela.edu
```

Enter the eight-digit code within 15 minutes. Resend replaces the old code, with a 60-second cooldown. Five wrong attempts lock the challenge. The inbox is a local operator command, not an HTTP endpoint. Default data is in `instance/`; change `FITNESS_DATA_DIR` or `FITNESS_PORT` if needed.

## Docker
Start Docker Desktop or another Docker engine, then:

```sh
docker compose up --build -d
# Read a local demo verification message:
docker compose exec fitness-tracker python -m flask --app src.app mail-preview --email demo@calstatela.edu
# Stop while keeping records:
docker compose down
```

Compose publishes only `127.0.0.1:8080`, runs the app as UID 10001, and retains the database, key, and preview mail in a named volume. **`docker compose down -v` deletes that volume.** Stop any other app using port 8080 first. All eight Python packages and the Python base-image digest are pinned.

## Use the app
1. Verify your account, then open **My profile**. Add interests, goals, and non-overlapping Pacific availability slots. Turn on discovery when ready; at least one interest and one slot are required.
2. **Find partners** by name, interest or day. Expand slots to check actual times. Invite someone with an optional introduction. Sending also shares your declared profile with that recipient.
3. **Invitations** shows incoming requests to accept/decline, sent requests to cancel, and accepted partners. A declined sender waits 24 hours before retrying the same student.
4. **My workouts** lets you create a routine or log a session. Edit/delete your own records and filter history by date/activity. Deleting a routine retains historical logs and their saved routine names.
5. **Overview** shows your Monday–Sunday totals and personal target. Choose another week or edit its target without changing other weeks.
6. **Shared goals** lets accepted partners propose a fixed weekly combined target. The recipient separately accepts sharing that entire week's totals, including prior sessions. Archive to stop sharing; change a target by archiving and reproposing. Ending a partnership archives its pending and active goals.

Workouts: 1–1,440 whole minutes, valid date 1900–9998, activity 1–80 characters, notes up to 1,000. Routines: name/activity up to 80 each, instructions up to 2,000. Personal goals: 1–10,080 minutes; shared goals: 1–20,160 combined minutes. Percentages can exceed 100%. History filters are independent of the dashboard week selector.

## Shared access and privacy
Students must connect to **the same running server** to discover one another. Separate downloads have separate databases. The default local URL is available only on its computer; GitHub hosts source, not the running app. Remote hosting is a separate deployment step requiring HTTPS, secure cookies, trusted hosts, real mail delivery, and review of consent/retention/recovery requirements.

Discovery exposes only declared profile details to verified users. Turning discovery off blocks new searches/invites; existing invite participants and partners retain profile access. Only an active, accepted shared goal exposes weekly totals to its two members. Inactive goal metadata remains visible to that pair, with totals removed.

The server/computer operator and backup holders can read stored files; SQLite and preview mail are not encrypted at rest. Use synthetic data in this demo. No private workouts, codes, or passwords go to GitHub, Jira, TestRail, analytics, or fitness services automatically. Password recovery and account-deletion UI are not included. Sign out on shared computers. Optional SMTP environment settings are in [.env.example](.env.example); an actual mail provider is not connected or delivery-tested.

## Existing records and backups
The v1 upgrade creates `fitness.sqlite3.before-student-accounts.bak`, then leaves old records unclaimed and invisible to accounts. Nothing is assigned to the first registrant. The local operator can inspect counts:

```sh
python -m flask --app src.app legacy-status
# Only after confirming actual ownership and keeping the backup:
python -m flask --app src.app claim-legacy --email OWNER@calstatela.edu --yes
```

Use the Docker exec prefix for container data. A conflicting weekly personal target aborts import without changing records; reconcile it privately before retrying. For backups, stop the server and copy the entire data directory privately; restore while stopped and preserve the current copy. See the [manual](docs/user-manual.tex) for Docker copy/ownership details. Do not upload DB files, `.eml` mail, `.env`, keys, or backups.

## Project structure
```text
src/
  app.py, db.py, security.py, validation.py, mail.py
  features/      # accounts, profiles/search, invitations, workouts/routines, goals
  templates/     # application shell and dialogs
  static/js/     # separate browser feature modules
  static/        # base and student UI styles
tests/           # isolated multi-account and migration integration checks
docs/            # six evolving LaTeX documents, Jira plan, test preparation/evidence
```

## Checks and submission documents
```sh
python -m unittest discover -s tests -v
```

See [four genuine TestRail report PDFs and their source register](docs/testing/README.md), [executed verification](docs/testing/verification.md), and [29 original prepared cases](docs/testing/test-cases.csv). The three original group exports remain unchanged. The fourth is a current-build follow-up with **2 passed and 1 blocked**; its automated-suite case contains 23 passing subchecks. A later [current-build mobile/keyboard acceptance check passed](docs/testing/mobile-keyboard-2026-12-15.md) after fixes, recorded as C49/T109 in R14 and supplemental report 6. Original C48/C73 comment reconciliation still requires access to the group workspace. Confirm the fourth report allocation with the instructor; the assignment names only three testing snapshots. CSVs and local test output are not exported reports.

| Requirement | Source |
| --- | --- |
| Accounts/profile requirements | [group2_SRS.tex](docs/group2_SRS.tex) |
| Architecture/database/shared goals | [group2_SDD.tex](docs/group2_SDD.tex) |
| Formal objectives/setup/usage | [user-manual.tex](docs/user-manual.tex) |
| All pages/tools, student search, dependencies | [design-spec.tex](docs/design-spec.tex) |
| All four snapshot objectives | [snapshot-objectives.tex](docs/snapshot-objectives.tex) |
| High-level data/access workflow | [workflow.tex](docs/workflow.tex) |
| Invitation sprint plan | [jira-tasks.md](docs/jira-tasks.md) |

Compile sources with Tectonic or `latexmk -pdf`. Keep one evolving SRS/SDD and preserve real versions in Git; tag snapshots only after actual group review. No individual task assignment implies completion or instructor approval.

```mermaid
flowchart TD
  U[Student browser] --> A[School account and code verification]
  A --> S[Flask + Waitress: verified session and permission checks]
  S --> D[(SQLite: accounts and owner-scoped data)]
  S --> M[Private local preview inbox; optional SMTP]
  S --> P[Opted-in profiles and in-app invitations]
  P --> G[Accepted partnership + separate shared-goal acceptance]
  G --> T[Two members see weekly totals only]
  S --> O[Owner sees private routines, logs and personal dashboard]
```

## Final Project Presentation

CS3338 - Software Engineering Tools
Fall 2026 - Group 2

[Watch our final project presentation on YouTube](https://www.youtube.com/watch?v=lG30-TelJyg)


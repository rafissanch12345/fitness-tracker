# Fitness Tracker

A local, single-user workout tracker built by **Group 2**. Record workouts, set weekly activity targets, and see your week in motion.

- **GitHub:** https://github.com/rafissanch12345/fitness-tracker
- **Jira:** https://cs3338-group2.atlassian.net/browse/FIT
- **Status:** working implementation for team review. TestRail execution/exports and milestone approval are still pending.

## Goals
Keep workout records in one place, make weekly progress easy to understand, retain records across restarts, and provide a reproducible course demonstration. This is a personal tracker, not a medical advice service.

## Features
- Dashboard with minutes, workout count, active days, a daily chart, and goal progress.
- Create, edit, and delete workouts, with validation and delete confirmation.
- History with inclusive date filters and case-insensitive exact activity filtering.
- Independent goals for each Monday-start week, including progress above 100%.
- Local SQLite persistence, keyboard-accessible forms, and responsive navigation.

## Run locally
Verified with **Python 3.13.3** on macOS. Run from the repository root:
```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python serve.py
```
Open **http://127.0.0.1:8080**. Keep the terminal running; stop with Control+C.

Windows PowerShell activation: `.venv\Scripts\Activate.ps1` after `py -3.13 -m venv .venv`. Windows instructions have not been executed in this review.

The first run creates `instance/fitness.sqlite3` and a local session key. No account or sample records are required. Set `FITNESS_PORT` to use another port, or `FITNESS_DATA_DIR` to store data in a different directory. Keep the default loopback host for this local edition.

## Run with Docker
Start Docker Desktop or another Docker engine, then:
```sh
docker compose up --build -d
```
Open **http://127.0.0.1:8080**. If the local Python server is using 8080, stop it first. Compose publishes only to the host loopback address and saves the database in a named volume. Inside the container, the app runs as UID 10001.

```sh
docker compose logs
docker compose down
```
Stopping with `down` keeps the volume. **`docker compose down -v` deletes the volume and its saved records.** The base image is pinned by digest and all eight Python runtime packages are pinned in [requirements.txt](requirements.txt).

## How to use
1. Choose **Log a workout**. Enter a date, activity, whole-number duration, and optional notes; save.
2. Choose **Workout history** to filter, edit, or delete. **Keep workout** cancels deletion.
3. Use the week selector on Overview or Weekly goals. Weeks run Monday–Sunday.
4. Choose **Set weekly goal** and enter your target minutes. Each week has its own target. This is a personal tracking preference, not a health recommendation.

Workouts accept 1–1,440 minutes, activity names of 1–80 characters, notes up to 1,000 characters, and dates in 1900–9998. Goals accept 1–10,080 whole minutes. History filters are independent of the dashboard's selected week.

## Privacy and backups
Data stays in local SQLite storage. Anyone with sufficient access to the computer/database file may read it. There are no accounts and the database is not encrypted. Do not expose this edition as a shared internet service. No workout records are sent to GitHub, Jira, TestRail, analytics, or fitness services.

For a local backup, stop the server and copy `instance/fitness.sqlite3`. Restore while stopped and preserve a copy of the current file first. For Docker, stop the service with `docker compose stop`, find its container ID with `docker compose ps -aq fitness-tracker`, and copy `CONTAINER:/data/fitness.sqlite3` using `docker cp`; then use `docker compose start`. Restored container files must remain writable by UID 10001. See the [LaTeX user manual](docs/user-manual.tex) for details.

Deleting a workout removes it from active storage; user-made backups may still contain it. Uninstalling packages does not remove saved data. Stop the app before deliberately removing its database or Docker volume.

## Checks
```sh
python -m unittest discover -s tests -v
```
See [actual verification](docs/testing/verification.md). Automated tests and browser/Docker checks are separate from the **four still-required TestRail exports**. Prepared cases: [test-cases.csv](docs/testing/test-cases.csv). The instructor must clarify the fourth report, since the instructions name only three testing snapshots.

## Required documents
| Requirement | File |
| --- | --- |
| One evolving SRS | [group2_SRS.tex](docs/group2_SRS.tex) |
| One evolving SDD | [group2_SDD.tex](docs/group2_SDD.tex) |
| README / user manual | [user-manual.tex](docs/user-manual.tex) |
| Page/tool and dependency design | [design-spec.tex](docs/design-spec.tex) |
| Objectives for all snapshots | [snapshot-objectives.tex](docs/snapshot-objectives.tex) |
| High-level workflow | [workflow.tex](docs/workflow.tex) |
| TestRail evidence instructions | [testing/README.md](docs/testing/README.md) |

Build each source with a standard LaTeX installation (`latexmk -pdf`) or Tectonic. Version 1.0 remains the original Snapshot 1 planning baseline; the current SRS/SDD version is 1.1. Preserve real milestone revisions in Git, and tag snapshots only when genuinely reviewed/completed.

## Workflow
```mermaid
flowchart TD
    U[Local user] --> B[Browser: dashboard, history, goals]
    B -->|Local HTTP / JSON| A[Flask + Waitress: validate and calculate]
    A -->|Results / errors| B
    A -->|Parameterized reads and writes| D[(Local SQLite database)]
    D -->|Records| A
    G[GitHub: source and documents]
    J[Jira: tasks]
    T[TestRail: case and run evidence]
```
GitHub, Jira, and TestRail are development tools outside the workout data path. A public code repository does not host the running fitness app.

## Team review
Jira FIT-1–FIT-9 are assigned to Rafael Sanchez, Juan Contreras, Kyle M Hulog, KyuHo Lee, and Luc Sanders. Tasks remain open for review; assignments do not imply an individual's completed work or instructor approval. Final submission still needs group acceptance and four genuine TestRail exports.

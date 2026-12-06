# Observed verification — December 5–6, 2026

This is local verification evidence, **not a TestRail export** and not independent group acceptance. The group has not identified its TestRail site. The four required TestRail run reports remain outstanding.

## Automated integration suite

Command from repository root: `python -m unittest discover -s tests -v`.

**Result: 11 tests passed**, using isolated temporary SQLite files and synthetic records. The clean run completed in 0.075 seconds on the local machine. Coverage includes:

- Create/read and persistence after constructing a fresh application instance.
- Invalid dates, activities, notes, booleans/fractional/out-of-range durations, and unknown payload fields.
- Inclusive date filters, newest-date/tie ordering, and Unicode-insensitive activity matching.
- Partial edits preserving other fields, summary refresh, deletion, and missing records.
- Monday/Sunday boundaries, active-day counts, no-goal/empty states, goal updates, isolation across weeks, and progress above 100%.
- Missing CSRF token, foreign Origin, unsupported content type, untrusted Host, and security response headers.
- SQL-like activity names and script-like notes treated as data.

## Browser observations

Chrome on macOS, using synthetic records:

- Empty initial dashboard shows zero totals and No goal set.
- Empty submission shows field errors and preserves the valid date.
- Saved Walking / 30 minutes appears in history and the weekly chart/totals.
- A 60-minute target saves; an edit to 45 minutes survives page reload and shows **75%**, **45 of 60 minutes**.
- Filtering by a nonmatching Running activity shows the expected empty-filter state.
- Keep workout cancels deletion and preserves the record.
- Confirmed deletion removes the synthetic record, leaving history empty.
- At **390 × 844** viewport size the overview was readable and document scroll width equaled client width (390px). Desktop layout was also inspected. This was not a comprehensive assistive-technology or cross-browser audit.

The temporary test workout was removed through the confirmation flow. Runtime data is excluded from Git, the Docker build context, and the downloadable source archive.

## Docker and Compose

Docker Engine **29.8.2**. The pinned Python base resolved to the digest documented in Dockerfile/design-spec.tex.

- `docker build` succeeded; the application image installed all eight pinned packages.
- Container `/health` returned `{"status":"ok"}`.
- Process UID was **10001**, not root.
- A synthetic workout and weekly target survived a container restart using a named volume.
- The temporary workout was removed after the persistence check.
- The final digest-pinned Dockerfile also built with Compose; `docker compose config --quiet` passed and `docker compose up --build -d` started the application with **127.0.0.1:8080 → 8080**.

The final Compose application is separate from the isolated persistence-check container. No image was pushed to a container registry.

## Request timing sample

With 1,000 synthetic workouts in a temporary database, a single Flask test-client request took:

| Endpoint | Time |
| --- | ---: |
| `/api/workouts` | 2.57 ms |
| `/api/summary?week=2026-12-01` | 0.79 ms |

Both met the proposed one-second API target in this local sample. These are in-process server checks, not a browser/network load test or a general performance guarantee.

## Documentation

The six standalone LaTeX documents compiled with Tectonic and were rendered for visual review: SRS, SDD, user manual, design specification, snapshot objectives, and workflow. Version 1.0 SRS/SDD sources are preserved in a separate Git baseline commit; current sources are version 1.1. No historical snapshot tags or instructor approvals were fabricated.

## Environment and limitations

Local Python **3.13.3**, local SQLite **3.49.1**. Container Python **3.13.3**, container SQLite **3.40.1**. No Windows execution, public deployment, multi-user account testing, or real TestRail run was performed. The application is intentionally single-user/local. Group review and four genuine TestRail exports are required before final submission.

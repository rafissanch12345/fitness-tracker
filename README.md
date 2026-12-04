# Fitness Tracker

Planning starter for a course project owned by **rafissanch12345**.

**Status:** documentation draft only. No fitness application, container, or completed test runs are included yet.

- Public repository: https://github.com/rafissanch12345/fitness-tracker
- **Jira: TODO — add the real project URL before submission.**

## Objective
Help an individual log workouts, set weekly activity goals, and review progress. The proposed first release runs locally for one user, using a browser interface, Python/Flask, and SQLite. These choices are a draft for review.

## Submission documents
| Requirement | File |
| --- | --- |
| Software Design Document | [docs/sdd.tex](docs/sdd.tex) |
| Software Requirements Specification | [docs/srs.tex](docs/srs.tex) |
| README / user manual in LaTeX | [docs/user-manual.tex](docs/user-manual.tex) |
| Design and dependency specification | [docs/design-spec.tex](docs/design-spec.tex) |
| All four snapshot objectives | [docs/snapshot-objectives.tex](docs/snapshot-objectives.tex) |
| High-level workflow | [docs/workflow.tex](docs/workflow.tex) |
| Four genuine TestRail exports, still needed | [docs/testing/README.md](docs/testing/README.md) |

## Workflow (proposed)
```mermaid
flowchart TD
    U[Local user] --> B[Browser: dashboard, workouts, goals]
    B -->|Local HTTP requests| A[Application: validation and calculations]
    A -->|Results and errors| B
    A -->|Read and write| D[(Local SQLite database)]
    D -->|Records| A
    G[GitHub: source and documents]
    J[Jira: tasks]
    T[TestRail: tests and reports]
```
The application accesses the database. People with access to the computer/database file can also access saved data. GitHub, Jira, and TestRail are project tools outside the workout data path. A public repository does not make the application available online.

## Download and use
Once published, choose **Code → Download ZIP** on GitHub or clone this repository. There are no application startup commands yet because application code has not been written. Start with Snapshot 1 in the objectives document.

## Build the documents
Install a LaTeX distribution with `latexmk`, then run from the repository root:
```sh
cd docs
latexmk -pdf -interaction=nonstopmode -halt-on-error sdd.tex srs.tex user-manual.tex design-spec.tex snapshot-objectives.tex workflow.tex
```
Each document is standalone. LaTeX compilation has not been checked in this environment because the tools are unavailable.

## Snapshot process
Keep one evolving SRS and one evolving SDD. At each actual milestone, update revision histories and commit the corresponding changes. Create tags `snapshot-1`, `snapshot-2`, `snapshot-3`, and `snapshot-4` when those milestones are reached. Do not create historical snapshots without the work/evidence.

## Before submission
- Add the actual Jira link here and in `docs/user-manual.tex`.
- Review scope, requirements, page inventory, and snapshot objectives with your team.
- Implement the app; document and verify its installation and container instructions.
- Pin all runtime dependencies and record the complete dependency inventory.
- Replace report placeholders with four actual TestRail exports.
- Ask the instructor which fourth test report is intended: the assignment names only three testing snapshots.
- Compile and review every LaTeX document.
- Verify the repository is public and submit its real GitHub URL.

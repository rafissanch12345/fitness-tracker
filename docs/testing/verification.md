# Current testing update — December 15, 2026 Pacific

Mobile and keyboard acceptance passed after fixes on application `d3de608`. See [the executed checklist, fixes, dimensions, screenshots and limitations](mobile-keyboard-2026-12-15.md), [Passed T109](https://rafaelsa.testrail.io/index.php?/tests/view/109) and [report 6](https://rafaelsa.testrail.io/index.php?/reports/view/6). Fresh backend regression: **23 tests passed in 3.304 seconds**. Original C73 and C48/T107 retain their historical statuses pending original-comment reconciliation. This is an independent current-build check, not group milestone sign-off.

---

# Historical testing update — December 13, 2026 Pacific

Tested build: **72fb246**; application code unchanged from **56515f3**. The current public build was refreshed before the follow-up. Command `python -m unittest discover -s tests -v` passed **23 tests in 3.338 seconds** under Python 3.13.3 using isolated temporary databases and synthetic students.

A separate local preview server at 127.0.0.1:8083 was used for browser checks: synthetic registration and local inbox verification; wrong password produced the generic rejection; correct password restored verified private navigation; logout returned the account screen. The routine dialog initially focused its close button, Tab moved to routine-name, and Escape restored focus to add-routine. These observed checks do not establish full mobile/keyboard acceptance.

A requested 390x844 browser override was not applied to the app tab: measured inner/client/scroll widths were all 1039. It was reset. Therefore no fresh 390px pass is claimed. Original group C73 remains Failed; the full follow-up is recorded Blocked pending original failure details and valid mobile/keyboard retesting.

Three group TestRail report PDFs were inspected from the repository, and a fourth report was generated from real recorded follow-up results in the accessible rafaelsa workspace. New run [R13](https://rafaelsa.testrail.io/index.php?/runs/view/13) and [report 4](https://rafaelsa.testrail.io/index.php?/reports/view/4): **2 passed, 1 blocked, 0 untested**. The automated-suite result represents 23 subchecks under one TestRail case. See [the report register](README.md) for exact source workspaces, original results, time zones and remaining review requirements. Four PDFs are present; milestone acceptance and instructor confirmation of the fourth allocation remain pending.

---

## Historical local review — December 7, 2026

The following is preserved as the earlier review record, not a claim that its pending TestRail status remains current.

# Executed verification — student collaboration v2.0

Review date: December 7, 2026 (America/Los_Angeles). This replaces the v1.1 result summary; previous results remain in Git history. These observations are not TestRail exports or independent team acceptance.

## Automated integration checks

Command: `python -m unittest discover -s tests -v`.

- macOS / Python 3.13.3 / SQLite 3.49.1: **23 tests passed**.
- Pinned Docker Python 3.13.3 image / SQLite 3.40.1, UID 10001: **23 tests passed** using tests mounted read-only in a disposable container.
- Isolated temporary databases and synthetic users were used; no real mail or health information.
- Checks cover exact-domain registration/password hashing, code binding/expiry/attempt limits/resend, pending access denial, login throttling, logout/expiry/revocation, local mail file permissions/no HTTP inbox, simulated delivery failure, mocked SMTP TLS, CSRF/origin/host/JSON protections.
- Multi-account checks cover profile availability and opt-in search privacy, filtered results, invitation self/duplicate/crossed/recipient permissions, acceptance/decline/cancel/cooldown, owner-private routine/log CRUD, routine-name preservation after deletion, strict input validation, personal weekly summaries, normal app restart, shared-goal partnership/consent/aggregate boundaries, archiving/end-partnership, and v1 backup/quarantine/explicit claim/conflict rollback.

## Browser checks

Chrome against a separate local preview database at port 8082. Synthetic Alice Demo and Bob Demo addresses were used; data/messages remain outside the repository.

Observed: school-domain registration → private local inbox CLI → code verification → profile goal/interest/availability save and discovery opt-in. Second student registered and verified, found opted-in Alice, and sent an in-app introduction. Alice signed in and accepted the invitation. Alice proposed a 120-minute shared goal, created a 30-minute routine, and logged a session with a synthetic private note. Bob signed in, separately accepted the goal-sharing confirmation and saw 30/120 minutes (25%) while his own workout/routine lists remained empty and Alice’s note stayed absent.

A desktop search-form action-width issue was fixed during review and reloaded. Shared goals and My workouts were checked at 390px; document scrollWidth equaled clientWidth (390). Temporary viewport was restored. No JavaScript console errors were observed in the partner-search review. This is not a comprehensive accessibility, browser compatibility or load audit. Sender/recipient cards additionally expose the declared profile through a details control for invitation review.

## Container and documents

- Compose rebuilt and started successfully with loopback-only port publication and persistent existing volume.
- Running UID/GID: 10001. Health check: healthy.
- Existing volume was upgraded; legacy-status reported zero unclaimed workouts/goals in that volume. Seeded v1 preservation and conflict cases were exercised independently by automated tests.
- All six LaTeX sources compiled with Tectonic. All 33 rendered pages were visually reviewed. Sources remain the required submission documents; compiled review PDFs are supplied separately.

## Limitations recorded on December 7 (historical)

29 manual TestRail cases are prepared, including separate routine add/edit/delete cases. They have not been imported or executed in a TestRail workspace because its URL is unknown. **Four genuine TestRail reports are still outstanding.** The fourth report allocation needs instructor clarification.

Real SMTP delivery, multi-device HTTPS deployment, account recovery/deletion UI, broad accessibility testing and independent group review are not completed. Mocked TLS transport is not proof of real delivery. Local demo verification does not establish actual mailbox ownership or enrollment. Jira tasks remain open for human review rather than asserting teammates completed work.

## December 18, 2026 recheck

### LaTeX compilation and visual review

- Recompiled all six LaTeX source documents using `latexmk -pdf -interaction=nonstopmode -halt-on-error`.
- All six documents compiled successfully: design-spec, group2_SDD, group2_SRS, snapshot-objectives, user-manual, and workflow.
- Generated PDFs totaled 33 pages.
- Opened the generated PDFs in macOS Preview and visually reviewed all six documents.
- Documents opened successfully and appeared readable, with no obvious text clipping or overlapping content.
- The documents use primarily written explanations; pictures and tables were not included. They were not required for the reviewed content.
- Generated PDFs and temporary LaTeX build files were kept in `/tmp/fitness-tracker-latex-build/`, outside the project repository.
- This recheck confirms document compilation and visual review; it does not replace the separate TestRail execution or independent group review requirements.

### Workout functionality and accessibility review

- Successfully created and saved workout records.
- Confirmed saved workouts appeared in workout history.
- Confirmed workout records persisted after logout and login.
- Rapid duplicate submission resulted in only one workout record.
- Required field validation displayed an error.
- Keyboard navigation using Tab and Enter worked.
- Visible keyboard focus and input labels were reviewed.
- Delete confirmation and workout deletion worked.
- Application layout was reviewed on desktop and iPhone.
- Empty workout history displayed the expected message.
- Application refreshed and returned to the workout page successfully.
- Source inspection confirmed loading-screen implementation, accessible action labels, aria-busy attributes, and disabled submission buttons.
- The transient loading message was not visually confirmed.
- Screenshots were collected as supporting evidence.

### Automated testing

- Executed python -m unittest discover -s tests -v.
- All 23 automated tests passed.

### Release documentation review

- Reviewed the eight pinned Python dependencies in requirements.txt.
- Reviewed the document inventory and recent Git version history.
- Reviewed GETTING-STARTED.md and outstanding submission requirements.
- Independent team approval and genuine TestRail reports remain outstanding.

### FIT-11: Recipient-only acceptance of partner requests

- Reviewed build v2.0 against SRS IN-02.
- All six collaboration tests passed in 1.089 seconds.
- One supplemental automated test passed in 0.184 seconds.
- Confirmed recipient-only invitation acceptance.
- Sender and outsider acceptance attempts returned HTTP 404.
- Repeated responses returned HTTP 409.
- Confirmed exactly one partnership appears for both accounts.
- Private workout logs remain protected.
- Partnership acceptance does not automatically activate shared goals.
- Synthetic test accounts were used.
- Group review and actual TestRail ST-12 execution remain pending.

### Final submission clarification

The merged main branch contains four genuine TestRail PDF reports in docs/testing/reports. Earlier statements about missing reports describe the previous review state. Independent team approval, historical test-result reconciliation, and instructor confirmation of the fourth report allocation remain pending.


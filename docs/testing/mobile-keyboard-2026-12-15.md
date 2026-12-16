# Mobile and keyboard acceptance — December 15, 2026 Pacific

**Result: the independently scoped current-build acceptance case passed.** Tested local application commits `eee525e` (focus/form changes) and `d3de608` (320px native times), based on group source `6b60cce`. The teammate's snapshot-objectives revision was preserved. Review used Chrome on macOS with measured responsive viewports and synthetic local data at `127.0.0.1:8084`; runtime databases, preview mail, passwords and session keys are outside this repository.

[TestRail C49 / UI-01](https://rafaelsa.testrail.io/index.php?/cases/view/49), [run R14](https://rafaelsa.testrail.io/index.php?/runs/view/14), [Passed result T109](https://rafaelsa.testrail.io/index.php?/tests/view/109), [supplemental report 6](https://rafaelsa.testrail.io/index.php?/reports/view/6). Server timestamps show December 16 UTC, equivalent to December 15 Pacific. One TestRail acceptance case contains the checks below; it is not a set of separately imported results.

## Executed checks

| Area | Actual result |
| --- | --- |
| Page reflow | All six signed-in screens (Overview, Find partners, Invitations, My workouts, Shared goals, My profile) plus login and registration measured at **320×740, 390×844 and 1280×900**. Document clientWidth/scrollWidth were **320/320, 390/390 and 1280/1280**. Pending verification additionally measured at 390px. |
| Dialog keyboard controls | Workout, routine, personal goal, partner invitation, shared goal and confirmation dialogs checked at **1280px and 390px**. Forward field traversal, Tab/Shift+Tab boundaries, Cancel and Escape passed. Native date segments/picker controls were traversed with real keyboard events. |
| Current-page navigation | Enter on navigation focuses the selected main region. Skip to content focuses the visible account/main region and preserves the selected route. |
| Profile availability | Adding focuses the new day selector. Removing focuses a neighboring slot or Add a time slot when none remain. Day and time controls remain readable at 320px; final widths were **238px** with internal client/scroll widths **236/236**. |
| Validation | Invalid login, registration, verification, profile, routine, workout and shared-goal submissions expose associated labels/errors and focus the invalid input. Shared-goal dialog at 320px measured client/scroll width **290/290**. |
| Asynchronous changes | Login, logout and local code verification focus the correct screen. Completed profile save retains its button focus. Routine edit/save restores the rebuilt Edit action. Accepting a synthetic shared goal or cancelling an invitation focuses current main when the original action disappears. |
| Progress and errors | Personal progress has an accessible label and visible `25%` and `30 of 120 minutes` text. The browser error log was empty after the review. |
| Backend regression | `python -m unittest discover -s tests -v`: **23 passed in 3.304 seconds**, Python 3.13.3, isolated temporary databases and synthetic students. This is a fresh local run, not a fresh Docker test. |

## Defects found and fixed

1. The skip link targeted the signed-in main region when signed out, and changing the hash could reset the selected screen. It now focuses the currently visible main region without changing the route.
2. Availability removal lost focus; adding a slot did not focus its controls. Focus now follows the changed slot list.
3. The day selector and native time fields were cramped at narrow widths. Small forms stack; availability controls use their own rows at 320px.
4. Shift+Tab could leave an open native dialog for browser chrome. Dialog key handling now wraps both Tab boundaries while retaining native Escape and inert background behavior.
5. Successful redraws could remove the focused card action; disabling a form submit could lose focus. Stable action keys and completion recovery return to the rebuilt action or the current main region. Account and page transitions also receive a meaningful focus destination.

## Reproduce

Run the documented local app with a separate disposable data directory. Create synthetic students through registration and the local demo inbox; opt in to discovery, accept one partnership and prepare an incoming/outgoing invitation, routine, workout, personal goal and shared-goal proposal. Execute the C49 steps in TestRail at the measured dimensions above. Use keyboard Enter/Tab/Shift+Tab/Escape; inspect `document.activeElement`, visible labels/error associations and document clientWidth/scrollWidth after the action finishes. Date inputs have multiple native keyboard segments. Wait for form busy state to clear before judging final focus. Do not use real school credentials or personal fitness information.

The [source manifest](evidence/mobile-keyboard-2026-12-15/source-manifest.sha256) identifies the exact reviewed files when publication creates separate GitHub upload commits. The live supplemental report is available; the browser security policy blocked its native PDF export. The original four genuine report PDFs remain intact.

## Evidence and boundaries

- [Recorded measurements and keyboard traces](evidence/mobile-keyboard-2026-12-15/measurements.json)
- [320px availability fields](evidence/mobile-keyboard-2026-12-15/availability-320.jpg)
- [390px shared-goal validation](evidence/mobile-keyboard-2026-12-15/goal-errors-390.jpg)
- [390px overview and textual progress](evidence/mobile-keyboard-2026-12-15/overview-390.jpg)

The original group **C73 remains Failed** and prior **C48/R13/T107 remains Blocked**. C48 explicitly requires the original C73 failure comments, and fitness.testrail.io still required a login during this review. Those records and their PDFs were not rewritten. C49 independently verifies the published ST-28 behaviors on the current build; a group tester must reconcile the original comments before claiming that historical defect is closed. This review does not certify physical phones, touch/virtual-keyboard behavior, screen readers, WCAG conformance, Safari/Firefox, production email delivery or independent team acceptance. The instructor still needs to confirm which fourth report allocation is intended.

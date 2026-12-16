# TestRail reports and current status

**December 15 update:** [current-build mobile/keyboard acceptance passed](mobile-keyboard-2026-12-15.md) on application `d3de608`, recorded as [C49/T109 in R14](https://rafaelsa.testrail.io/index.php?/tests/view/109) and [supplemental report 6](https://rafaelsa.testrail.io/index.php?/reports/view/6). The four earlier PDFs below remain historical exports.

Four genuine TestRail-generated report PDFs are in [reports/](reports/). The original three group exports are unchanged. The fourth is a current-build follow-up from the workspace accessible to Rafael; it is not a retroactive snapshot run.

| Report | Source | Recorded results |
| --- | --- | --- |
| [Snapshot 2 Summary](reports/Snapshot%202%20Summary%20-%20TestRail.pdf) | [fitness report 9](https://fitness.testrail.io/index.php?/reports/view/9), KyuHo Lee, Dec. 11, 2026 | 14 cases: 13 passed, 1 blocked (C50 login/logout/session). |
| [Snapshot 3 Summary](reports/Snapshot%203%20Summary%20-%20TestRail.pdf) | [fitness report 11](https://fitness.testrail.io/index.php?/reports/view/11), KyuHo Lee, Dec. 11, 2026 | 11 cases: 11 passed. |
| [Snapshot 4 Summary](reports/Snapshot%204%20Summary%20-%20TestRail.pdf) | [fitness report 12](https://fitness.testrail.io/index.php?/reports/view/12), KyuHo Lee, Dec. 11, 2026 | 4 cases: 3 passed, 1 failed (C73 responsive keyboard review). |
| [Snapshot 4 Follow-up Regression](reports/Snapshot%204%20Follow-up%20Regression%20-%20TestRail.pdf) | [rafaelsa report 4](https://rafaelsa.testrail.io/index.php?/reports/view/4), [run R13](https://rafaelsa.testrail.io/index.php?/runs/view/13), Dec. 13, 2026 Pacific | 3 follow-up cases: 2 passed, 1 blocked. The automated-suite case contains 23 passing integration checks; it is one TestRail case, not 23 separately imported results. |

## Workspace and date boundaries

The group workspace is https://fitness.testrail.io. It was not accessible with Rafael's current login during this follow-up. The new follow-up lives in https://rafaelsa.testrail.io, project 2, suite 6. Original cases/results in the group workspace were not modified. TestRail records the new report at December 14, 2026 04:32 UTC, equivalent to December 13, 2026 20:32 Pacific. The PDF is downloaded directly from TestRail and has not been edited or regenerated locally.

## What remains

- Reconcile the original C73 failure comments in the group workspace. Current-build measured mobile/keyboard checks passed under separate C49/T109; C48 explicitly requires the original comments, so historical REG-03 remains Blocked and group C73 remains Failed until reviewed there.
- The login/session follow-up passed current browser checks and automated expiry/revocation checks, but the historical group C50 result remains Blocked until reviewed by that workspace's authorized tester.
- Ask the instructor whether the current-build regression summary is the intended fourth report; the assignment names only three testing snapshots. Four report files do not imply all acceptance criteria passed.
- Complete independent team review and reconcile results in the group workspace when access is available. No previous snapshot dates or outcomes were fabricated.

[test-cases.csv](test-cases.csv) retains the 29 original prepared cases matching the group reports' subject areas. The three follow-up cases are documented in [follow-up-cases.csv](follow-up-cases.csv); neither CSV is a run report. [verification.md](verification.md) separates current executed checks from historical local verification.

Use synthetic data. Never upload credentials, verification mail, session cookies, or databases to TestRail or GitHub. Real SMTP delivery remains unconfigured and untested.

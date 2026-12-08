# Automated account and collaboration checks

Run `python -m unittest discover -s tests -v` from the repository root after installing requirements.

23 isolated tests use temporary databases, captured or private preview email, and synthetic students. Coverage includes domain/code/session controls, profile availability and opt-in privacy, recipient-only invitations, routine/log ownership and CRUD, personal totals, shared-goal consent/archival, restarts and safe legacy migration. SMTP transport is mocked, not real delivery.

Prepared manual TestRail cases also cover pagination and wider UI review. Local automated results are not genuine TestRail run exports; see docs/testing/verification.md.

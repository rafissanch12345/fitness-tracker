# Automated integration checks

From the repository root after installing requirements:

```sh
python -m unittest discover -s tests -v
```

Tests create isolated temporary databases and synthetic records. They cover persistence, CRUD, validation, filters, week boundaries, targets, request protections, and safe handling of text resembling executable content. These are not TestRail run exports. See `docs/testing/verification.md` for observed browser/Docker evidence.

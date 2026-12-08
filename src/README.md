# Student collaboration application

`app.py` creates the Flask app and registers the accounts, profiles/search, partner invitation, workout/routine and goal blueprints in `features/`. Shared validation, storage/migration, session security and mail transport are separate modules.

The browser shell is `templates/index.html`. Feature modules under `static/js/` use same-origin JSON APIs; `style.css` and `student.css` provide the responsive UI without a build step or external assets. Start with `python serve.py` from the repository root; see the root README for registration and local demo inbox instructions.

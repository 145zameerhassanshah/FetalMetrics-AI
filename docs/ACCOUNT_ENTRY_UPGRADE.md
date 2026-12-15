# FetalMetrics AI — product entry and account recovery upgrade

Install over the previously tested `FetalMetrics_Consolidated_Source.zip` baseline (revision e25b734df865). This is a source patch, not a replacement for the database, checkpoint, datasets, or frontend dependencies.

## Installation
1. Stop frontend and backend; back up source and run `python -m scripts.backup_database --confirm-offline` in the project root.
2. Extract the upgrade archive and merge its contents into the project root, preserving directory paths. Never delete data, outputs, .venv, frontend/node_modules or local environment settings.
3. Run `python -m alembic -c alembic.enterprise.ini upgrade head`. Expected revision `f36c845ea976 (head)`.
4. Run `python -m scripts.release_check` and inspect every result. Then run backend and frontend normally. Visit `http://localhost:3000/` for the landing page.

## Existing workspace
Sign in with existing credentials. Do not delete your database or re-register to test registration. Staff accounts continue to be created by the authorized administrator through existing staff management. Change password remains in Profile.

## First workspace setup (empty migrated database only)
In the backend terminal, set an unpredictable setup key, for example PowerShell `$env:FM_SETUP_KEY = (python -c "import secrets; print(secrets.token_urlsafe(32))")`. Keep the value private; use it in the first-workspace registration form. Start the backend in that same terminal, then visit `/register`. The server rejects setup when any organization or user exists, even if a valid key is submitted. It rejects setup by default when the key is not configured. Remove the setup key and restart the backend after registration. Do not enable or test first registration on an existing workspace by deleting records. For demonstrations, use an independently migrated, isolated database and storage configuration.

## Password recovery
The local deployment does not send email. After verifying the account holder, a trusted local operator runs `python -m scripts.issue_recovery_code` in the project root with the same database environment as the backend. The code is valid for 15 minutes; deliver it privately. The user opens Forgot password → I have a recovery code, enters the code and new password, then signs in. Reset invalidates all existing sessions and all recovery codes for that account. Passwords and raw recovery codes are not stored in the database. The audit event for local code issuance records the affected account, not a separate operator identity (the terminal operator is outside the authenticated application). Do not expose the terminal or recovery-code output to untrusted users.

## Verification and limitations
Ten backend tests passed in the container, including fresh isolated migrations, registration gate, recovery expiry and replay, session revocation and existing patient/examination/review/report tests. 67 TypeScript source files passed syntax transpilation; dependency-aware type checking, production build, responsive browser review, trained model inference with the existing local checkpoint, and local migration from the user's real database still require local verification. No full translation, theme toggle, custom RBAC, AI assistant or new trained model is included in this patch. The existing three roles and permissions are unchanged. Clinical intended-use information remains on public information, results, reports and Help pages.

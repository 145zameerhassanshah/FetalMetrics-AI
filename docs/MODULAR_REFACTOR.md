# Modular refactor — patient, pregnancy and staff use cases

Based on the merged Integrated Source, Workflow Upgrade and SaaS Workspace Upgrade archives. No new migrations, models, runtime sample records or UI placeholders.

Patient and staff HTTP routers now delegate to individual CRUD operations. Shared patient lookup, validation, access and audit helpers are separate. Pregnancy operations live under their own module. SQL remains in the existing transaction-owning use cases and lookup repositories; a full ORM/repository migration is not part of this batch. Frontend patient types are split from the API service, with compatibility type exports.

Prerequisite: existing Integrated Source + latest SaaS Workspace Upgrade installed. Stop both servers, back up database and source, merge ZIP contents into project root. Do not delete data, outputs, environment or dependencies.

Run `python -m unittest discover -s backend/tests -v` then `python -m scripts.release_check`. Five tests passed in isolated temporary database in authoring environment; integration coverage expanded to all patient and pregnancy operations. TypeScript syntax checked, not full typecheck/build. No trained model inference or live browser test performed.

Dynamic RBAC, account recovery, remaining frontend component decomposition and further repository separation are not included in this batch.

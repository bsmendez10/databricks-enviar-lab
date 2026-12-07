# Testing strategy

The pytest suite uses synthetic vehicle records and runs locally without Databricks credentials. The test harness loads selected code cells from the tracked notebooks and executes those cells directly, so the validation rules remain in one place.

## Run locally

Use Python 3.11 and Java 11 to match CI. PySpark 3.5.10 supports Java 11 and 17, and pytest 9.2.0 requires Python 3.10 or newer. The dependency file pins the direct and transitive test packages for the Python 3.11 CI environment, including the Windows-only pytest dependency. CI selects the Python 3.11 and Temurin 11 release lines so runtime patches can update. Set `JAVA_HOME` to your JDK if Spark cannot locate Java. Dependency installation requires network access. Test execution uses a local Spark driver and loopback networking.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts/check_source.py
.\.venv\Scripts\python.exe -m pytest -q
```

To run the Bronze and configuration tests without starting Spark, append `tests/test_bronze.py tests/test_bundle.py` to the pytest command.

## GitHub Actions and branch protection

The CI workflow at `.github/workflows/ci.yml` runs on pull requests targeting `develop` or `main`. The **Static checks and pytest** job checks Python syntax and notebook outputs, then runs the full pytest suite, including the offline bundle checks for DEV, TEST, and PROD. A failed dependency install, static check, or test fails the job. The workflow uses read-only repository contents permission and requires no Azure or Databricks credentials.

After GitHub records a successful CI run, a repository admin can configure merge protection:

1. Open **Settings → Branches** and create or edit a branch protection rule for each exact branch name, `develop` and `main`.
2. Enable **Require a pull request before merging** and **Require status checks to pass before merging**.
3. Select **Static checks and pytest** from GitHub Actions as displayed in the check picker. Enable the up-to-date branch requirement if the team wants CI to pass against the latest base before merging.
4. Save the rules and verify on a pull request that GitHub requires the check. Keep force pushes and branch deletion disabled for protected branches.

See [GitHub's branch protection instructions](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/managing-a-branch-protection-rule).

### Current laboratory limitation and production controls

The repository is private and GitHub returned HTTP 403 for branch protection and repository rulesets with the current entitlement. The isolated failure demonstration confirmed that CI reports a failed check but GitHub still considers the pull request mergeable. The lab accepts this limitation. A maintainer must review the exact PR head and its successful CI result before merging into `develop` or `main`. Avoid direct pushes, force pushes, and branch deletion on both base branches.

For production, keep the repository private and use a GitHub entitlement that supports protection for private repositories. Require pull requests, at least one reviewer independent of the author, the successful **Static checks and pytest** check, and up-to-date branches. Disable force pushes, deletion, and routine bypass. Protect changes to CI, deployment workflows, and Terraform with designated reviewers. Verify on a disposable PR that a failed check actually blocks merging. Separately verify the deployment environment's branch restrictions and independent approval support before granting production workflow federation.

## Implemented tests

| Area | Coverage |
| --- | --- |
| Bronze | Executes the production snapshot validation and task-value cells with a stubbed Spark table and Databricks task values. Checks every required column, valid and empty snapshots, and successful row-count publication. |
| Silver | Executes the production input cell and `validate_vehicles` against local PySpark DataFrames. Checks valid records, missing columns, empty snapshots, null required fields, permitted null `LastChangeLSN`, whitespace-only plates, year boundaries, duplicate vehicle IDs, and duplicate plates. |
| Bundle configuration | Reads the actual bundle and job YAML for DEV, TEST, and PROD. Checks shared notebook references, catalog and job names, deployment roots, Bronze path isolation, agreement between task and trigger paths, and both paused triggers. |

Cells are selected by a line of production code, so moving the code can require updating a test selector. The bundle tests resolve the substitutions they assert locally. They do not call the Databricks CLI or validate workspace permissions. The Silver tests build fixtures with Spark SQL literals and run the validation rules and input guard on the local JVM, without Python workers, Delta writes, or the Databricks Jobs runtime.

## Planned integration tests

- **Silver Delta MERGE.** Use disposable Delta tables to verify inserts, changed-value updates, unchanged rows, retained rows absent from the snapshot, and rejection of conflicts with retained plates. Verify that invalid input writes the latest quarantine attempt and leaves the Silver table unmodified.
- **Gold SCD Type 2.** Insert a synthetic vehicle, change a tracked attribute, and verify that the old version closes and exactly one new version becomes current. Check valid intervals and that a vehicle absent from the snapshot remains current. Use a runtime that supports the notebook's Delta identity column.
- **Idempotency.** Replay identical snapshots and verify stable Silver contents and stable Gold history and current keys. Repeat an invalid snapshot and verify that quarantine represents the latest attempt without accumulating duplicates. Test repair or rerun after a controlled partial failure.

These integration tests require a compatible Delta runtime and isolated test tables and storage. Tests of Databricks task values, workflow branching, and repair runs also require an approved Databricks execution environment.

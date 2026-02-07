# SQLMesh GitHub CI/CD Automation

> Automate testing, environment creation, and production deployment for SQLMesh projects through GitHub pull requests.

## Overview

### What is this?

This workflow automates the deployment lifecycle for [SQLMesh](https://github.com/TobikoData/sqlmesh) data transformation projects using GitHub Actions. When a pull request is opened, the bot automatically runs unit tests, creates an isolated PR environment for data validation, generates a production deployment plan, and deploys to production upon approval -- all without leaving the GitHub PR interface.

### Why use this?

Without CI/CD automation, deploying data transformation changes requires manual steps: running tests locally, creating preview environments by hand, reviewing plan output in a terminal, and coordinating deployment timing with teammates. This is error-prone and slows down iteration. The SQLMesh GitHub bot eliminates this friction by integrating directly into the pull request workflow that teams already use.

### When to use this?

Use this workflow when your team:
- Manages a SQLMesh project in a GitHub repository
- Wants automated testing on every PR
- Needs isolated data environments for reviewing changes before they hit production
- Requires approval gates before production deployments

**Example use cases:**
- A data team deploying incremental model changes with automated backfill validation
- Enforcing required approvals from a data lead before production deployments
- Automatically creating virtual PR environments so reviewers can query changed data
- Running the full test suite on every commit to catch regressions early

---

## Quick Start

### Prerequisites

- Python 3.9+
- A SQLMesh project in a GitHub repository
- GitHub Actions enabled on the repository
- Database credentials configured as GitHub secrets (or DuckDB for testing)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-tobikodata-sqlmesh-github-cicd-automation.git
cd workflow-tobikodata-sqlmesh-github-cicd-automation
pip install -r requirements.txt
```

### Basic Setup

**1. Copy the workflow file to your SQLMesh project:**

```bash
python scripts/setup_bot.py --project-path /path/to/your/sqlmesh/project
```

Or manually copy `workflow_templates/sqlmesh_bot.yml` to your project's `.github/workflows/` directory.

**2. Add bot configuration to your project's `config.yaml`:**

```yaml
cicd_bot:
  type: github
  invalidate_environment_after_deploy: true
  skip_pr_backfill: true
  auto_categorize_changes:
    external: full
    python: indirect
    sql: indirect
    seed: full
```

**3. Push to GitHub and open a PR to see the bot in action.**

---

## Project Structure

```
workflow-tobikodata-sqlmesh-github-cicd-automation/
├── README.md
├── requirements.txt
├── .gitignore
├── workflow_templates/
│   ├── sqlmesh_bot.yml                  # Basic CI/CD workflow template
│   └── sqlmesh_bot_with_deploy.yml      # Variant with /deploy command support
├── config/
│   ├── bot_config.yaml                  # Annotated bot configuration reference
│   └── sqlmesh_config_example.yaml      # Full SQLMesh config example
├── src/
│   ├── __init__.py
│   ├── bot/
│   │   ├── __init__.py
│   │   ├── config.py                    # Bot configuration schema and validation
│   │   └── controller.py               # Pipeline orchestration logic
│   └── checks/
│       ├── __init__.py
│       ├── status.py                    # Check Run status formatting
│       └── reporter.py                  # GitHub API Check Run reporter
├── scripts/
│   ├── setup_bot.py                     # Set up the bot for a project
│   ├── run_bot_locally.py               # Test the bot pipeline locally
│   └── validate_config.py              # Validate bot configuration
├── examples/
│   └── sushi_project/                   # Complete working example project
│       ├── config.yaml
│       ├── models/
│       │   ├── raw_orders.sql
│       │   └── order_summary.sql
│       ├── tests/
│       │   └── test_order_summary.yaml
│       └── audits/
│           └── assert_positive_revenue.sql
└── docs/
    └── architecture.md                  # Pipeline architecture diagram
```

**Why this structure?** The repository is organized as a CI/CD toolkit:
- `workflow_templates/` contains ready-to-use GitHub Actions workflow templates (copy to `.github/workflows/` in your project)
- `config/` provides annotated configuration references
- `src/` contains the bot logic, separated into configuration and check reporting
- `scripts/` provides setup and validation entry points
- `examples/` includes a complete working SQLMesh project for testing

---

## Configuration

The bot is configured via the `cicd_bot` section in your SQLMesh project's `config.yaml`. See `config/bot_config.yaml` for a fully annotated reference.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `invalidate_environment_after_deploy` | Clean up PR environment after production deployment | `true` |
| `enable_deploy_command` | Allow `/deploy` command in PR comments | `false` |
| `merge_method` | Auto-merge strategy after deployment (`merge`, `squash`, `rebase`) | `null` (no auto-merge) |
| `skip_pr_backfill` | Skip loading historical data into PR environments | `true` |
| `auto_categorize_changes` | Automatically categorize model changes by type | `null` (manual) |
| `default_pr_start` | Start date for PR environment backfills | `null` |
| `run_on_deploy_to_prod` | Run pending intervals after deploying to production | `false` |
| `check_if_blocked_on_deploy_to_prod` | Verify branch protection before deploying | `true` |

### Auto-Categorization

Without auto-categorization, the bot requires manual intervention to classify model changes (breaking vs. non-breaking). Enable it to automate this:

```yaml
cicd_bot:
  auto_categorize_changes:
    external: full      # External model changes -> full refresh
    python: indirect    # Python model changes -> indirect (non-breaking)
    sql: indirect       # SQL model changes -> indirect (non-breaking)
    seed: full          # Seed changes -> full refresh
```

### Required Approvers

To require specific team members to approve before production deployment:

```yaml
users:
  - username: data_lead
    github_username: alice-gh
    roles:
      - required_approver
  - username: analytics_eng
    github_username: bob-gh
    roles:
      - required_approver
```

---

## Detailed Usage

### Pipeline Steps

The bot runs these steps automatically on every PR event:

#### 1. Automated Test Execution
Runs all unit tests defined in your project's `tests/` directory. Results appear as a GitHub Check Run with pass/fail details. Failed tests block all subsequent steps.

#### 2. PR Environment Creation
Creates an isolated virtual data environment named after the PR (e.g., `myrepo_42`). Only changed models are physically materialized -- unchanged data is shared with production via SQLMesh's virtual layer. Reviewers can query this environment to validate changes.

#### 3. Production Plan Preview
Generates a deployment plan showing what would happen if the PR were merged to production. The plan summary is posted as a Check Run, showing:
- Added, modified, and removed models
- Change categories (breaking/non-breaking)
- Required backfill scope

#### 4. Approval and Deployment
Once required approvers sign off, the bot applies the production plan. On success, it optionally auto-merges the PR and cleans up the PR environment.

### Workflow Variants

**Basic workflow** (`sqlmesh_bot.yml`):
- Triggers on `pull_request` and `pull_request_review` events
- Deployment requires approval from configured required approvers

**Deploy command workflow** (`sqlmesh_bot_with_deploy.yml`):
- Also listens for `issue_comment` events
- Users trigger deployment by commenting `/deploy` on the PR
- Requires `enable_deploy_command: true` and `merge_method` in bot config

### Running Locally

Test the pipeline steps locally before pushing:

```bash
# Validate your configuration
python scripts/validate_config.py --config-path /path/to/config.yaml

# See what the bot would do (dry run)
python scripts/run_bot_locally.py --project-path /path/to/project

# Run individual steps via the SQLMesh CLI
sqlmesh_cicd --paths /path/to/project github run-tests
sqlmesh_cicd --paths /path/to/project github update-pr-environment
sqlmesh_cicd --paths /path/to/project github gen-prod-plan
```

### GitHub Actions Secrets

Configure these as repository secrets under Settings > Secrets and variables > Actions:

| Secret | Required For | Example |
|--------|-------------|---------|
| `SNOWFLAKE_ACCOUNT` | Snowflake | `xy12345.us-east-1` |
| `SNOWFLAKE_USER` | Snowflake | `CI_USER` |
| `SNOWFLAKE_PASSWORD` | Snowflake | (password) |
| `GOOGLE_APPLICATION_CREDENTIALS` | BigQuery | (path to SA key) |
| `DATABRICKS_ACCESS_TOKEN` | Databricks | `dapi...` |

DuckDB requires no secrets and is a good choice for testing the bot setup.

---

## Development

### Running Scripts

```bash
# Set up the bot for a new project
python scripts/setup_bot.py --project-path ./examples/sushi_project --skip-validation

# Validate configuration
python scripts/validate_config.py --config-path ./examples/sushi_project/config.yaml --verbose

# Test locally with a mock event
python scripts/run_bot_locally.py --project-path ./examples/sushi_project
```

### Syntax Check

```bash
python -m py_compile src/bot/config.py
python -m py_compile src/bot/controller.py
python -m py_compile src/checks/status.py
python -m py_compile src/checks/reporter.py
python -m py_compile scripts/setup_bot.py
python -m py_compile scripts/validate_config.py
python -m py_compile scripts/run_bot_locally.py
```

---

## References

- [SQLMesh Documentation](https://sqlmesh.readthedocs.io/)
- [SQLMesh GitHub Integration Guide](https://sqlmesh.readthedocs.io/en/stable/integrations/github/)
- [SQLMesh GitHub Repository](https://github.com/TobikoData/sqlmesh)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [GitHub Check Runs API](https://docs.github.com/en/rest/checks/runs)

---

## License

This project is provided as a reference implementation. See the [SQLMesh license](https://github.com/TobikoData/sqlmesh/blob/main/LICENSE) for the upstream project's terms.

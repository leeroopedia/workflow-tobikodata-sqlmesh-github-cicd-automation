# Pipeline Architecture

## Execution Flow

The SQLMesh GitHub CI/CD bot follows a sequential pipeline triggered by PR events:

```
PR Event (open/sync/review/comment)
        │
        ▼
┌───────────────────┐
│  1. Run Linter    │ ── Fail ──▶ Report & Stop
└───────────────────┘
        │ Pass
        ▼
┌───────────────────┐
│  2. Run Tests     │ ── Fail ──▶ Report & Stop
└───────────────────┘
        │ Pass
        ▼
┌───────────────────┐
│  3. Check         │
│  Approvers        │ ── No approval ──▶ Skip deploy
└───────────────────┘
        │
        ▼
┌───────────────────┐
│  4. Update PR     │
│  Environment      │ ── Fail ──▶ Report & Stop
└───────────────────┘
        │ Success
        ▼
┌───────────────────┐
│  5. Generate      │
│  Prod Plan        │ ── Fail ──▶ Report & Stop
└───────────────────┘
        │ Success
        ▼
┌───────────────────┐
│  6. Deploy to     │
│  Production       │ ── Fail ──▶ Report error
└───────────────────┘
        │ Success
        ▼
  Auto-merge PR &
  Cleanup PR env
```

## Component Architecture

The bot follows a **Command Pattern**:

- **CLI Layer** (`sqlmesh_cicd`): Parses arguments, delegates to controller
- **Controller** (`GithubController`): Orchestrates workflow, manages GitHub API state
- **Commands**: Individual operations (run_tests, update_pr_environment, etc.)
- **Check Reporter**: Updates GitHub Check Runs for each pipeline step

## Key Design Decisions

1. **Virtual Environments**: PR environments use SQLMesh's virtual data layer, sharing unchanged data with production. Only modified models are materialized, minimizing compute costs.

2. **Sequential Execution**: Steps run in order with fail-fast behavior. Failed tests block environment creation, preventing wasted compute on environments that won't be deployed.

3. **Concurrency Control**: The GitHub Actions workflow uses a concurrency group per PR number, cancelling in-progress runs when new commits are pushed.

4. **Idempotent Operations**: Each step can be re-run safely. The bot handles already-existing environments and plans gracefully.

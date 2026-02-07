"""
GitHub Check Run status management.

Provides utilities for creating and updating GitHub Check Runs that report
the status of each CI/CD pipeline step (tests, PR environment, prod plan,
deployment). Check Runs appear in the PR's "Checks" tab.

Reference: sqlmesh/integrations/github/cicd/controller.py (update_*_check methods)
"""

import logging
import typing as t
from datetime import datetime, timezone

from src.bot.controller import GithubCheckConclusion, GithubCheckStatus

logger = logging.getLogger(__name__)

# Maximum byte length for GitHub Check Run summaries
MAX_SUMMARY_BYTES = 65535


def build_check_run_params(
    name: str,
    head_sha: str,
    status: GithubCheckStatus,
    title: str,
    conclusion: t.Optional[GithubCheckConclusion] = None,
    summary: t.Optional[str] = None,
) -> t.Dict[str, t.Any]:
    """Build parameters for creating or updating a GitHub Check Run.

    Args:
        name: Check run name (e.g., "SQLMesh - Run Unit Tests").
        head_sha: The SHA of the PR's head commit.
        status: Current check status (queued, in_progress, completed).
        title: Short title displayed in the check output.
        conclusion: Final conclusion (only when status is completed).
        summary: Detailed markdown summary of the check results.

    Returns:
        Dictionary of parameters suitable for the GitHub Check Runs API.

    Example:
        >>> params = build_check_run_params(
        ...     name="SQLMesh - Run Unit Tests",
        ...     head_sha="abc123",
        ...     status=GithubCheckStatus.COMPLETED,
        ...     title="Tests Passed",
        ...     conclusion=GithubCheckConclusion.SUCCESS,
        ...     summary="All 42 tests passed.",
        ... )
    """
    current_time = datetime.now(timezone.utc).isoformat()

    params: t.Dict[str, t.Any] = {
        "name": name,
        "head_sha": head_sha,
        "status": status.value,
    }

    if status == GithubCheckStatus.IN_PROGRESS:
        params["started_at"] = current_time
    if status == GithubCheckStatus.COMPLETED:
        params["completed_at"] = current_time
    if conclusion:
        params["conclusion"] = conclusion.value

    full_summary = summary or title
    chunks = chunk_message(full_summary)
    params["output"] = {
        "title": title,
        "summary": chunks[0] if chunks else title,
    }
    if len(chunks) > 1:
        params["output"]["text"] = chunks[1]
        logger.warning("Check summary was truncated due to size limits")

    return params


def chunk_message(message: str, max_bytes: int = MAX_SUMMARY_BYTES) -> t.List[str]:
    """Split a message into chunks that fit within GitHub API byte limits.

    Args:
        message: The message to split.
        max_bytes: Maximum byte length per chunk.

    Returns:
        List of message chunks, each within the byte limit.
    """
    encoded = message.encode("utf-8")
    return [
        encoded[i : i + max_bytes].decode("utf-8", "ignore")
        for i in range(0, len(encoded), max_bytes)
    ]


def format_test_check_title(passed: bool, total: int, failures: int) -> str:
    """Format a human-readable title for test check results.

    Args:
        passed: Whether all tests passed.
        total: Total number of tests run.
        failures: Number of failed tests.

    Returns:
        Formatted title string.
    """
    if passed:
        return f"Tests Passed ({total} tests)"
    return f"Tests Failed ({failures}/{total} failed)"


def format_pr_environment_title(env_name: str) -> str:
    """Format the title for PR environment check.

    Args:
        env_name: The PR environment name.

    Returns:
        Formatted title string.
    """
    return f"PR Virtual Data Environment: {env_name}"


def format_deployment_conclusion_title(
    conclusion: GithubCheckConclusion,
) -> str:
    """Format the title for production deployment check.

    Args:
        conclusion: The deployment conclusion.

    Returns:
        Human-readable title for the deployment status.
    """
    titles = {
        GithubCheckConclusion.SUCCESS: "Deployed to Prod",
        GithubCheckConclusion.FAILURE: "Failed to deploy to prod",
        GithubCheckConclusion.CANCELLED: "Cancelled deploying to prod",
        GithubCheckConclusion.SKIPPED: "Skipped deployment",
        GithubCheckConclusion.ACTION_REQUIRED: "Failed due to error applying plan",
    }
    return titles.get(conclusion, f"Unexpected conclusion: {conclusion.value}")

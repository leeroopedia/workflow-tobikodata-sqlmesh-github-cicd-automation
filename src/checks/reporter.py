"""
Check Run reporter that interfaces with the GitHub API.

Manages creation and updates of GitHub Check Runs to provide
real-time feedback on CI/CD pipeline progress directly in the PR.

Reference: sqlmesh/integrations/github/cicd/controller.py (_update_check method)
"""

import logging
import os
import typing as t

from src.bot.controller import GithubCheckConclusion, GithubCheckStatus
from src.checks.status import build_check_run_params

logger = logging.getLogger(__name__)


class CheckReporter:
    """Reports CI/CD pipeline status via GitHub Check Runs.

    Creates and updates Check Runs on the PR's head commit to provide
    status feedback for each pipeline step. Supports both GitHub Actions
    (real API calls) and local development (console output).

    Args:
        repo: PyGithub Repository object.
        head_sha: SHA of the PR's head commit.
    """

    def __init__(self, repo: t.Any, head_sha: str) -> None:
        self._repo = repo
        self._head_sha = head_sha
        self._check_runs: t.Dict[str, t.Any] = {}

    @property
    def running_in_github_actions(self) -> bool:
        """Whether the bot is running inside GitHub Actions."""
        return os.environ.get("GITHUB_ACTIONS") == "true"

    def update(
        self,
        name: str,
        status: GithubCheckStatus,
        title: str,
        conclusion: t.Optional[GithubCheckConclusion] = None,
        summary: t.Optional[str] = None,
    ) -> None:
        """Create or update a GitHub Check Run.

        If the check already exists, it is updated in place. Otherwise,
        a new check run is created on the PR's head commit.

        Args:
            name: Check run name (e.g., "SQLMesh - Run Unit Tests").
            status: Current status of the check.
            title: Short title for the check output.
            conclusion: Final conclusion (required when status is COMPLETED).
            summary: Detailed markdown summary.
        """
        params = build_check_run_params(
            name=name,
            head_sha=self._head_sha,
            status=status,
            title=title,
            conclusion=conclusion,
            summary=summary,
        )

        if self.running_in_github_actions:
            self._update_via_api(name, params)
        else:
            self._update_via_console(name, params)

    def _update_via_api(self, name: str, params: t.Dict[str, t.Any]) -> None:
        """Update check run through the GitHub API.

        Args:
            name: Check run name for lookup.
            params: API parameters from build_check_run_params.
        """
        if name in self._check_runs:
            check_run = self._check_runs[name]
            update_params = {
                k: v
                for k, v in params.items()
                if k not in ("name", "head_sha", "started_at")
            }
            check_run.edit(**update_params)
            logger.debug("Updated existing check run: %s", name)
        else:
            self._check_runs[name] = self._repo.create_check_run(**params)
            logger.debug("Created new check run: %s", name)

    def _update_via_console(self, name: str, params: t.Dict[str, t.Any]) -> None:
        """Print check run output to console for local development.

        Args:
            name: Check run name.
            params: API parameters (used for display).
        """
        output = params.get("output", {})
        title = output.get("title", name)
        summary = output.get("summary", "")
        print(f"\n--- CHECK: {title} ---")
        print(summary)
        print(f"--- END CHECK ---\n")

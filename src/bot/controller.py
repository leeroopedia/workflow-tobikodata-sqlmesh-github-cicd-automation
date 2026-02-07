"""
GitHub CI/CD controller that orchestrates the bot workflow.

This module provides the core orchestration logic for the SQLMesh GitHub
CI/CD bot, coordinating test execution, PR environment management,
production plan generation, and deployment.

Reference: sqlmesh/integrations/github/cicd/controller.py
"""

import json
import logging
import os
import typing as t
from enum import Enum
from pathlib import Path

logger = logging.getLogger(__name__)


class GithubCheckStatus(str, Enum):
    """Status values for GitHub Check Runs."""

    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class GithubCheckConclusion(str, Enum):
    """Conclusion values for completed GitHub Check Runs."""

    SUCCESS = "success"
    FAILURE = "failure"
    NEUTRAL = "neutral"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"
    ACTION_REQUIRED = "action_required"
    SKIPPED = "skipped"


class BotCommand(Enum):
    """Commands that can be issued via PR comments."""

    INVALID = 1
    DEPLOY_PROD = 2

    @classmethod
    def from_comment_body(
        cls, body: str, namespace: t.Optional[str] = None
    ) -> "BotCommand":
        """Parse a bot command from a PR comment body.

        Args:
            body: The comment text.
            namespace: Optional command prefix (e.g., "sqlmesh").

        Returns:
            The parsed BotCommand, or INVALID if unrecognized.
        """
        body = body.strip()
        namespace = namespace.strip() if namespace else ""
        command_map = {
            namespace + "/deploy": cls.DEPLOY_PROD,
        }
        return command_map.get(body, cls.INVALID)


class GithubEvent:
    """Parses and provides access to GitHub Actions event payloads.

    The event payload is provided by GitHub Actions as a JSON file
    at the path specified by the GITHUB_EVENT_PATH environment variable.

    Args:
        payload: The parsed event payload dictionary.
    """

    def __init__(self, payload: t.Dict[str, t.Any]) -> None:
        self.payload = payload

    @classmethod
    def from_path(cls, path: t.Union[str, Path]) -> "GithubEvent":
        """Load event from a JSON file path."""
        with open(Path(path), "r", encoding="utf-8") as f:
            return cls(payload=json.load(f))

    @classmethod
    def from_env(cls) -> "GithubEvent":
        """Load event from the GITHUB_EVENT_PATH environment variable."""
        return cls.from_path(os.environ["GITHUB_EVENT_PATH"])

    @property
    def is_review(self) -> bool:
        """Whether this event is a pull request review."""
        return bool(self.payload.get("review"))

    @property
    def is_comment(self) -> bool:
        """Whether this event is a comment with a body."""
        comment = self.payload.get("comment")
        return bool(comment and comment.get("body"))

    @property
    def is_comment_added(self) -> bool:
        """Whether this is a newly added comment (not deleted)."""
        return self.is_comment and self.payload.get("action") != "deleted"

    @property
    def is_pull_request(self) -> bool:
        """Whether this event involves a pull request."""
        return bool(self.payload.get("pull_request"))

    @property
    def pull_request_url(self) -> str:
        """Extract the pull request API URL from the event payload."""
        if self.is_review:
            return self.payload["review"]["pull_request_url"]
        if self.is_comment:
            return self.payload["issue"]["pull_request"]["url"]
        if self.is_pull_request:
            return self.payload["pull_request"]["_links"]["self"]["href"]
        raise RuntimeError("Unable to determine pull request URL from event payload")

    @property
    def comment_body(self) -> t.Optional[str]:
        """The body text of a comment event, if present."""
        if self.is_comment_added:
            return self.payload["comment"]["body"]
        return None


class PullRequestInfo:
    """Parsed pull request identification from a GitHub API URL.

    Args:
        owner: Repository owner (user or organization).
        repo: Repository name.
        pr_number: Pull request number.
    """

    def __init__(self, owner: str, repo: str, pr_number: int) -> None:
        self.owner = owner
        self.repo = repo
        self.pr_number = pr_number

    @property
    def full_repo_path(self) -> str:
        """Full repository path as 'owner/repo'."""
        return f"{self.owner}/{self.repo}"

    @classmethod
    def from_pull_request_url(cls, url: str) -> "PullRequestInfo":
        """Parse PR info from a GitHub API URL.

        Args:
            url: GitHub pull request API URL.

        Returns:
            PullRequestInfo with owner, repo, and PR number.

        Example:
            >>> info = PullRequestInfo.from_pull_request_url(
            ...     "https://api.github.com/repos/acme/project/pulls/42"
            ... )
            >>> info.owner
            'acme'
        """
        owner, repo, _, pr_number = url.split("/")[-4:]
        return cls(owner=owner, repo=repo, pr_number=int(pr_number))


class CICDController:
    """Orchestrates the SQLMesh GitHub CI/CD pipeline.

    This is a reference implementation showing how the GithubController
    coordinates the CI/CD workflow steps. In production, use SQLMesh's
    built-in ``sqlmesh_cicd`` CLI which provides the full implementation.

    The controller manages:
        - Unit test execution via ``run_tests``
        - PR environment creation via ``update_pr_environment``
        - Production plan generation via ``gen_prod_plan``
        - Production deployment via ``deploy_to_prod``
        - GitHub Check Run status reporting

    Args:
        paths: SQLMesh project path(s).
        token: GitHub API token.
        config: Optional SQLMesh config path or name.
    """

    CHECK_NAMES = {
        "tests": "SQLMesh - Run Unit Tests",
        "linter": "SQLMesh - Linter",
        "pr_environment": "SQLMesh - PR Environment Synced",
        "prod_plan": "SQLMesh - Prod Plan Preview",
        "prod_deploy": "SQLMesh - Prod Environment Synced",
        "approval": "SQLMesh - Has Required Approval",
    }

    def __init__(
        self,
        paths: t.Union[str, t.List[str]],
        token: str,
        config: t.Optional[str] = None,
    ) -> None:
        self.paths = [paths] if isinstance(paths, str) else paths
        self.token = token
        self.config = config

        # In production, these are initialized from the GitHub event and API:
        #   self._event = GithubEvent.from_env()
        #   self._client = Github(auth=Token(token))
        #   self._context = Context(paths=self.paths, config=self.config)
        logger.info(
            "CICDController initialized with paths=%s, config=%s",
            self.paths,
            self.config,
        )

    def run_all(self) -> None:
        """Execute the complete CI/CD pipeline in order.

        This is the main entry point that runs all steps:
            1. Run linter
            2. Run unit tests
            3. Check required approvers (if configured)
            4. Create/update PR environment
            5. Generate production plan preview
            6. Deploy to production (if approved and targeting prod branch)

        Raises:
            RuntimeError: If any step fails.
        """
        logger.info("Starting full CI/CD pipeline run")

        # Step 1: Run linter
        logger.info("Step 1: Running linter...")
        linter_passed = self._run_linter()

        # Step 2: Run tests
        logger.info("Step 2: Running unit tests...")
        tests_passed = self._run_tests()

        if not linter_passed or not tests_passed:
            raise RuntimeError(
                "Linter or unit tests failed. Skipping remaining steps."
            )

        # Step 3: Update PR environment
        logger.info("Step 3: Creating/updating PR environment...")
        pr_env_updated = self._update_pr_environment()

        # Step 4: Generate production plan
        if pr_env_updated:
            logger.info("Step 4: Generating production plan preview...")
            self._gen_prod_plan()
        else:
            logger.warning("Skipping prod plan - PR environment not updated")

        logger.info("CI/CD pipeline completed successfully")

    def _run_linter(self) -> bool:
        """Run the SQLMesh linter on the project models.

        Returns:
            True if linting passed, False otherwise.
        """
        logger.info("Running linter on project models")
        # In production: self._context.lint_models()
        return True

    def _run_tests(self) -> bool:
        """Execute all unit tests in the project.

        Returns:
            True if all tests passed, False otherwise.
        """
        logger.info("Running unit tests")
        # In production: result, output = self._context._run_tests()
        # return result.wasSuccessful()
        return True

    def _update_pr_environment(self) -> bool:
        """Create or update the PR's virtual data environment.

        Returns:
            True if the environment was successfully updated.
        """
        logger.info("Updating PR environment")
        # In production:
        #   plan = self._context.plan(environment=pr_env_name, ...)
        #   self._context.apply(plan)
        return True

    def _gen_prod_plan(self) -> bool:
        """Generate a production deployment plan preview.

        Returns:
            True if the plan was generated successfully.
        """
        logger.info("Generating production plan")
        # In production:
        #   plan = self._context.plan("prod", no_gaps=True, ...)
        #   summary = self.get_plan_summary(plan)
        return True

    def deploy_to_prod(self) -> None:
        """Deploy the production plan.

        This applies the generated plan to the production environment,
        then optionally merges the PR and cleans up the PR environment.

        Raises:
            RuntimeError: If deployment fails.
        """
        logger.info("Deploying to production")
        # In production:
        #   self._context.apply(self.prod_plan)
        #   self.try_merge_pr()
        #   self.try_invalidate_pr_environment()

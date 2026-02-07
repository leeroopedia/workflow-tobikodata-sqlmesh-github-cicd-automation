#!/usr/bin/env python3
"""
Run the SQLMesh CI/CD bot locally for testing and development.

Simulates the bot's pipeline steps without GitHub Actions by using a
mock event payload. Useful for verifying configuration and debugging
before pushing changes.

Usage:
    python scripts/run_bot_locally.py --project-path /path/to/project
    python scripts/run_bot_locally.py --project-path . --event-path event.json
    python scripts/run_bot_locally.py --help
"""

import argparse
import json
import logging
import sys
import tempfile
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def create_mock_event(
    owner: str = "example-org",
    repo: str = "example-repo",
    pr_number: int = 1,
) -> dict:
    """Create a mock GitHub PR event payload for local testing.

    Args:
        owner: Repository owner.
        repo: Repository name.
        pr_number: Pull request number.

    Returns:
        Dictionary mimicking a GitHub Actions pull_request event payload.
    """
    return {
        "action": "synchronize",
        "pull_request": {
            "number": pr_number,
            "head": {
                "sha": "abc123def456",
                "ref": "feature/my-changes",
            },
            "base": {
                "ref": "main",
            },
            "_links": {
                "self": {
                    "href": f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"
                }
            },
        },
    }


def run_pipeline_locally(project_path: Path, event_path: Path) -> None:
    """Run the CI/CD pipeline steps locally using sqlmesh_cicd.

    This function demonstrates how the pipeline runs. For actual local
    testing, use the sqlmesh_cicd CLI directly.

    Args:
        project_path: Path to the SQLMesh project.
        event_path: Path to the GitHub event JSON file.
    """
    logger.info("Project path: %s", project_path)
    logger.info("Event path: %s", event_path)

    # Load and display event
    with open(event_path, "r") as f:
        event = json.load(f)
    logger.info(
        "Event: PR #%s (%s -> %s)",
        event.get("pull_request", {}).get("number", "?"),
        event.get("pull_request", {}).get("head", {}).get("ref", "?"),
        event.get("pull_request", {}).get("base", {}).get("ref", "?"),
    )

    # Demonstrate the pipeline steps
    steps = [
        ("Linter", "Checking SQL model syntax and style"),
        ("Unit Tests", "Running project test suite"),
        ("PR Environment", "Creating isolated virtual environment for PR"),
        ("Prod Plan Preview", "Generating deployment plan for production"),
        ("Required Approval", "Checking for required approver sign-off"),
        ("Production Deploy", "Applying plan to production environment"),
    ]

    logger.info("=" * 60)
    logger.info("CI/CD Pipeline Steps:")
    logger.info("=" * 60)

    for i, (name, description) in enumerate(steps, 1):
        logger.info("  Step %d: %s - %s", i, name, description)

    logger.info("=" * 60)
    logger.info("")
    logger.info("To run these steps for real, use the sqlmesh_cicd CLI:")
    logger.info("")
    logger.info("  # Run all steps:")
    logger.info("  GITHUB_EVENT_PATH=%s sqlmesh_cicd --paths %s github run-all", event_path, project_path)
    logger.info("")
    logger.info("  # Or run individual steps:")
    logger.info("  sqlmesh_cicd --paths %s github run-tests", project_path)
    logger.info("  sqlmesh_cicd --paths %s github update-pr-environment", project_path)
    logger.info("  sqlmesh_cicd --paths %s github gen-prod-plan", project_path)
    logger.info("  sqlmesh_cicd --paths %s github deploy-production", project_path)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--project-path",
        type=Path,
        default=Path("."),
        help="Path to the SQLMesh project root (default: current directory).",
    )
    parser.add_argument(
        "--event-path",
        type=Path,
        default=None,
        help="Path to a GitHub event JSON file. If not provided, a mock event is created.",
    )
    parser.add_argument(
        "--owner",
        type=str,
        default="example-org",
        help="Repository owner for mock event (default: example-org).",
    )
    parser.add_argument(
        "--repo",
        type=str,
        default="example-repo",
        help="Repository name for mock event (default: example-repo).",
    )
    parser.add_argument(
        "--pr-number",
        type=int,
        default=1,
        help="PR number for mock event (default: 1).",
    )
    args = parser.parse_args()

    project_path = args.project_path.resolve()

    if args.event_path:
        event_path = args.event_path.resolve()
    else:
        # Create a temporary mock event file
        event = create_mock_event(args.owner, args.repo, args.pr_number)
        tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, prefix="gh_event_"
        )
        json.dump(event, tmp, indent=2)
        tmp.close()
        event_path = Path(tmp.name)
        logger.info("Created mock event file: %s", event_path)

    run_pipeline_locally(project_path, event_path)


if __name__ == "__main__":
    main()

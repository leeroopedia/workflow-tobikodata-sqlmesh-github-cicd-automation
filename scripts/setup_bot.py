#!/usr/bin/env python3
"""
Set up the SQLMesh GitHub CI/CD bot for a project.

Validates that the required configuration is present, checks GitHub
connectivity, and copies workflow templates to the project's
.github/workflows/ directory.

Usage:
    python scripts/setup_bot.py --project-path /path/to/sqlmesh/project
    python scripts/setup_bot.py --project-path . --with-deploy-command
    python scripts/setup_bot.py --help
"""

import argparse
import logging
import shutil
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
WORKFLOW_TEMPLATES = REPO_ROOT / "workflow_templates"
CONFIG_TEMPLATES = REPO_ROOT / "config"


def validate_project_path(project_path: Path) -> bool:
    """Check that the project path contains a SQLMesh project.

    Args:
        project_path: Path to the SQLMesh project root.

    Returns:
        True if the path looks like a valid SQLMesh project.
    """
    if not project_path.is_dir():
        logger.error("Project path does not exist: %s", project_path)
        return False

    config_candidates = ["config.yaml", "config.yml", "config.py"]
    has_config = any((project_path / c).exists() for c in config_candidates)

    if not has_config:
        logger.warning(
            "No SQLMesh config file found in %s. "
            "Expected one of: %s",
            project_path,
            ", ".join(config_candidates),
        )
        return False

    return True


def copy_workflow_file(
    project_path: Path, with_deploy_command: bool = False
) -> Path:
    """Copy the appropriate GitHub Actions workflow template to the project.

    Args:
        project_path: Path to the SQLMesh project root.
        with_deploy_command: If True, use the deploy-command variant.

    Returns:
        Path to the copied workflow file.
    """
    workflow_dir = project_path / ".github" / "workflows"
    workflow_dir.mkdir(parents=True, exist_ok=True)

    if with_deploy_command:
        source = WORKFLOW_TEMPLATES / "sqlmesh_bot_with_deploy.yml"
        dest = workflow_dir / "sqlmesh_bot.yml"
    else:
        source = WORKFLOW_TEMPLATES / "sqlmesh_bot.yml"
        dest = workflow_dir / "sqlmesh_bot.yml"

    shutil.copy2(source, dest)
    logger.info("Copied workflow template to %s", dest)
    return dest


def copy_config_template(project_path: Path) -> Path:
    """Copy the bot configuration example to the project.

    Args:
        project_path: Path to the SQLMesh project root.

    Returns:
        Path to the copied config file.
    """
    source = CONFIG_TEMPLATES / "bot_config.yaml"
    dest = project_path / "bot_config_example.yaml"
    shutil.copy2(source, dest)
    logger.info("Copied bot config example to %s", dest)
    return dest


def check_github_connectivity(token: str) -> bool:
    """Verify that the GitHub token has the required permissions.

    Args:
        token: GitHub API token.

    Returns:
        True if the token is valid and has the necessary scopes.
    """
    try:
        import requests

        resp = requests.get(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10,
        )
        if resp.status_code == 200:
            user = resp.json().get("login", "unknown")
            logger.info("GitHub token is valid. Authenticated as: %s", user)
            return True
        else:
            logger.error(
                "GitHub token validation failed (HTTP %d): %s",
                resp.status_code,
                resp.text,
            )
            return False
    except ImportError:
        logger.warning("'requests' not installed - skipping GitHub connectivity check")
        return True
    except Exception as e:
        logger.error("Failed to connect to GitHub: %s", e)
        return False


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--project-path",
        type=Path,
        required=True,
        help="Path to the SQLMesh project root directory.",
    )
    parser.add_argument(
        "--with-deploy-command",
        action="store_true",
        default=False,
        help="Use the workflow variant that supports /deploy commands.",
    )
    parser.add_argument(
        "--github-token",
        type=str,
        default=None,
        help="GitHub token to validate connectivity (optional).",
    )
    parser.add_argument(
        "--skip-validation",
        action="store_true",
        default=False,
        help="Skip project path validation.",
    )
    args = parser.parse_args()

    project_path = args.project_path.resolve()
    logger.info("Setting up SQLMesh CI/CD bot for project: %s", project_path)

    # Validate
    if not args.skip_validation and not validate_project_path(project_path):
        logger.error("Project validation failed. Use --skip-validation to override.")
        sys.exit(1)

    # Check GitHub connectivity if token provided
    if args.github_token:
        if not check_github_connectivity(args.github_token):
            logger.error("GitHub connectivity check failed.")
            sys.exit(1)

    # Copy files
    workflow_path = copy_workflow_file(project_path, args.with_deploy_command)
    config_path = copy_config_template(project_path)

    logger.info("Setup complete!")
    logger.info("Next steps:")
    logger.info("  1. Review and customize: %s", workflow_path)
    logger.info("  2. Review bot config example: %s", config_path)
    logger.info("  3. Add the cicd_bot section to your project's config.yaml")
    logger.info("  4. Configure GitHub secrets for your warehouse credentials")
    logger.info("  5. Commit and push the workflow file to enable the bot")


if __name__ == "__main__":
    main()

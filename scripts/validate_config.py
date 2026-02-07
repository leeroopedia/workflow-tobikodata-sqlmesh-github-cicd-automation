#!/usr/bin/env python3
"""
Validate SQLMesh CI/CD bot configuration.

Reads a SQLMesh project's configuration file and validates that the
cicd_bot section is correctly configured. Reports any issues that
would prevent the bot from operating correctly.

Usage:
    python scripts/validate_config.py --config-path /path/to/config.yaml
    python scripts/validate_config.py --config-path config.yaml --verbose
    python scripts/validate_config.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

import yaml

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def load_config(config_path: Path) -> dict:
    """Load and parse a YAML configuration file.

    Args:
        config_path: Path to the YAML config file.

    Returns:
        Parsed configuration dictionary.

    Raises:
        FileNotFoundError: If the config file doesn't exist.
        yaml.YAMLError: If the YAML is malformed.
    """
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r") as f:
        return yaml.safe_load(f) or {}


def validate_bot_config(config: dict) -> list:
    """Validate the cicd_bot section of a SQLMesh config.

    Args:
        config: The full parsed configuration dictionary.

    Returns:
        List of validation error/warning messages. Empty if valid.
    """
    issues: list = []

    bot_config = config.get("cicd_bot")
    if bot_config is None:
        issues.append("ERROR: No 'cicd_bot' section found in configuration.")
        issues.append("  Add a cicd_bot section to enable the GitHub CI/CD bot.")
        return issues

    if not isinstance(bot_config, dict):
        issues.append("ERROR: 'cicd_bot' must be a dictionary/mapping.")
        return issues

    # Check type
    bot_type = bot_config.get("type", "github")
    if bot_type != "github":
        issues.append(f"ERROR: Unsupported bot type '{bot_type}'. Only 'github' is supported.")

    # Validate deploy command requires merge method
    enable_deploy = bot_config.get("enable_deploy_command", False)
    merge_method = bot_config.get("merge_method")

    if enable_deploy and not merge_method:
        issues.append(
            "ERROR: 'merge_method' must be set when 'enable_deploy_command' is true."
        )

    if merge_method and merge_method not in ("merge", "squash", "rebase"):
        issues.append(
            f"ERROR: Invalid merge_method '{merge_method}'. "
            "Must be one of: merge, squash, rebase."
        )

    # Validate command namespace requires deploy command
    if bot_config.get("command_namespace") and not enable_deploy:
        issues.append(
            "ERROR: 'enable_deploy_command' must be true when 'command_namespace' is set."
        )

    # Warnings for common misconfigurations
    if bot_config.get("skip_pr_backfill") is None:
        issues.append(
            "WARNING: 'skip_pr_backfill' is not set. Defaults to true. "
            "Future SQLMesh versions may change this default."
        )

    # Validate auto_categorize_changes
    auto_cat = bot_config.get("auto_categorize_changes")
    if auto_cat is not None:
        if not isinstance(auto_cat, dict):
            issues.append("ERROR: 'auto_categorize_changes' must be a dictionary.")
        else:
            valid_categories = {"full", "indirect", "off", None}
            for key in ("external", "python", "sql", "seed"):
                val = auto_cat.get(key)
                if val is not None and val not in valid_categories:
                    issues.append(
                        f"WARNING: Unexpected auto_categorize_changes.{key} value: '{val}'. "
                        f"Expected one of: full, indirect, off."
                    )

    return issues


def validate_users_config(config: dict) -> list:
    """Validate the users section for required approvers.

    Args:
        config: The full parsed configuration dictionary.

    Returns:
        List of validation messages.
    """
    issues: list = []
    users = config.get("users", [])

    if not users:
        issues.append(
            "INFO: No 'users' section found. Required approvers will not be enforced."
        )
        return issues

    approvers = [
        u for u in users
        if isinstance(u, dict) and "required_approver" in (u.get("roles") or [])
    ]

    if approvers:
        for approver in approvers:
            if not approver.get("github_username"):
                issues.append(
                    f"WARNING: User '{approver.get('username', '?')}' is a required_approver "
                    "but has no github_username set."
                )

    return issues


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config-path",
        type=Path,
        required=True,
        help="Path to the SQLMesh config.yaml file.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        default=False,
        help="Show detailed validation output.",
    )
    args = parser.parse_args()

    config_path = args.config_path.resolve()
    logger.info("Validating configuration: %s", config_path)

    try:
        config = load_config(config_path)
    except FileNotFoundError as e:
        logger.error(str(e))
        sys.exit(1)
    except yaml.YAMLError as e:
        logger.error("Failed to parse YAML: %s", e)
        sys.exit(1)

    all_issues: list = []
    all_issues.extend(validate_bot_config(config))
    all_issues.extend(validate_users_config(config))

    errors = [i for i in all_issues if i.startswith("ERROR")]
    warnings = [i for i in all_issues if i.startswith("WARNING")]
    infos = [i for i in all_issues if i.startswith("INFO")]

    if args.verbose or all_issues:
        for issue in all_issues:
            if issue.startswith("ERROR"):
                logger.error(issue)
            elif issue.startswith("WARNING"):
                logger.warning(issue)
            else:
                logger.info(issue)

    if errors:
        logger.error("Validation FAILED with %d error(s).", len(errors))
        sys.exit(1)
    elif warnings:
        logger.warning(
            "Validation passed with %d warning(s).", len(warnings)
        )
    else:
        logger.info("Validation passed. Configuration looks good!")


if __name__ == "__main__":
    main()

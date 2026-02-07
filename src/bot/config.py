"""
Bot configuration module for the SQLMesh GitHub CI/CD bot.

Defines the configuration schema and validation for bot behavior including
deployment settings, PR environment options, and change categorization.
This mirrors the GithubCICDBotConfig from sqlmesh.integrations.github.cicd.config.

Reference: sqlmesh/integrations/github/cicd/config.py
"""

import typing as t
from enum import Enum
from dataclasses import dataclass, field


class MergeMethod(str, Enum):
    """Supported PR merge strategies for auto-merge after deployment."""

    MERGE = "merge"
    SQUASH = "squash"
    REBASE = "rebase"


@dataclass
class CategorizerConfig:
    """Configuration for automatic change categorization.

    Determines how different types of model changes are categorized
    to avoid requiring manual intervention during CI/CD.

    Attributes:
        external: Categorization for external model changes.
        python: Categorization for Python model changes.
        sql: Categorization for SQL model changes.
        seed: Categorization for seed model changes.
    """

    external: t.Optional[str] = None
    python: t.Optional[str] = None
    sql: t.Optional[str] = None
    seed: t.Optional[str] = None

    @classmethod
    def all_off(cls) -> "CategorizerConfig":
        """Return a config with all categorization disabled."""
        return cls()

    @classmethod
    def all_full(cls) -> "CategorizerConfig":
        """Return a config that fully categorizes all change types."""
        return cls(external="full", python="full", sql="full", seed="full")


@dataclass
class BotConfig:
    """Configuration for the SQLMesh GitHub CI/CD bot.

    This mirrors the GithubCICDBotConfig from the SQLMesh codebase and
    defines all configurable aspects of the bot's behavior.

    Attributes:
        invalidate_environment_after_deploy: Clean up PR environment after prod deploy.
        enable_deploy_command: Allow /deploy command in PR comments.
        merge_method: How to merge PR after deployment (merge/squash/rebase).
        command_namespace: Prefix for bot commands (e.g., "sqlmesh" -> "sqlmesh/deploy").
        auto_categorize_changes: Auto-categorization settings for model changes.
        default_pr_start: Default start date for PR environment backfills.
        skip_pr_backfill: Skip backfilling data in PR environments.
        pr_include_unmodified: Include unmodified models in PR environment.
        run_on_deploy_to_prod: Run pending intervals after deploying to prod.
        pr_environment_name: Custom prefix for PR environment names.
        pr_min_intervals: Minimum number of intervals for PR backfill.
        prod_branch_name: Branch name(s) considered as production.
        forward_only_branch_suffix: Suffix for branches that trigger forward-only plans.
        check_if_blocked_on_deploy_to_prod: Check merge status before deploying.
    """

    invalidate_environment_after_deploy: bool = True
    enable_deploy_command: bool = False
    merge_method: t.Optional[MergeMethod] = None
    command_namespace: t.Optional[str] = None
    auto_categorize_changes: t.Optional[CategorizerConfig] = None
    default_pr_start: t.Optional[str] = None
    skip_pr_backfill: bool = True
    pr_include_unmodified: bool = False
    run_on_deploy_to_prod: bool = False
    pr_environment_name: t.Optional[str] = None
    pr_min_intervals: t.Optional[int] = None
    prod_branch_name: t.Optional[str] = None
    forward_only_branch_suffix: str = "-forward-only"
    check_if_blocked_on_deploy_to_prod: bool = True

    def __post_init__(self) -> None:
        """Validate configuration constraints."""
        if self.enable_deploy_command and not self.merge_method:
            raise ValueError("merge_method must be set if enable_deploy_command is True")
        if self.command_namespace and not self.enable_deploy_command:
            raise ValueError("enable_deploy_command must be set if command_namespace is set")

    @property
    def prod_branch_names(self) -> t.List[str]:
        """Return list of branch names considered as production."""
        if self.prod_branch_name:
            return [self.prod_branch_name]
        return ["main", "master"]


def load_bot_config(config_dict: t.Optional[t.Dict[str, t.Any]] = None) -> BotConfig:
    """Load bot configuration from a dictionary.

    Args:
        config_dict: Configuration dictionary, typically from YAML parsing.
            If None, returns default configuration.

    Returns:
        Validated BotConfig instance.

    Example:
        >>> config = load_bot_config({
        ...     "enable_deploy_command": True,
        ...     "merge_method": "squash",
        ...     "skip_pr_backfill": True,
        ... })
    """
    if config_dict is None:
        return BotConfig()

    # Handle nested auto_categorize_changes
    if "auto_categorize_changes" in config_dict:
        cat = config_dict["auto_categorize_changes"]
        if isinstance(cat, dict):
            config_dict["auto_categorize_changes"] = CategorizerConfig(**cat)

    # Handle merge_method enum
    if "merge_method" in config_dict and isinstance(config_dict["merge_method"], str):
        config_dict["merge_method"] = MergeMethod(config_dict["merge_method"])

    return BotConfig(**config_dict)

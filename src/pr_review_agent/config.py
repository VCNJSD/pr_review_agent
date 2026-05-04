"""Configuration management."""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Global configuration."""

    # GitHub
    GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

    # OpenAI
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "gpt-4o-mini")

    # Review config
    MAX_DIFF_SIZE = 50000
    MAX_ISSUES_PER_PR = 30
    AUTO_FIX_ENABLED = os.getenv("AUTO_FIX_ENABLED", "true").lower() == "true"

    # Auto-fixable categories whitelist
    AUTO_FIXABLE_CATEGORIES = [
        "naming",
        "import",
        "exception",
        "logging",
        "comment",
        "whitespace",
        "type_hint",
    ]

    # Human-review required categories blacklist
    HUMAN_REQUIRED_CATEGORIES = [
        "security",
        "logic_error",
        "performance",
        "breaking_change",
        "db_operation",
        "concurrency",
    ]

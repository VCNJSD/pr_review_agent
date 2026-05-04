"""Reviewer Agent - optimized prompt + tool calling."""

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.tools import BaseTool
from typing import List
import json
import re

from ..models import Issue, Severity, Category
from ..config import Config


REVIEWER_SYSTEM_PROMPT = """You are a professional code review expert Agent. Your role is to analyze PR diffs and identify all code issues.

## Your Capabilities
You can call the following tools to gather more information:
- `get_file_content`: Get the full content of a file (for context understanding)
- `get_pr_diff`: Get the full PR diff
- `parse_diff`: Parse diff into structured format
- `extract_code_snippet`: Extract code context around a specific line

## Issue Categories

| Category | Description | Example |
|----------|-------------|---------|
| naming | Naming does not follow conventions | Variable `a` should be `user_count` |
| import | Import issues | Missing required import; unused import |
| exception | Exception handling issues | Should catch exception but doesn't; bare except |
| logging | Logging issues | Wrong log level; missing critical logs |
| comment | Comment issues | Outdated comment; complex logic missing comment |
| security | Security issues | SQL injection; XSS; hardcoded secrets |
| logic_error | Logic errors | Wrong condition; loop boundary error |
| performance | Performance issues | O(n^2) complexity; unnecessary DB queries |
| breaking_change | Breaking changes | Deleted or modified public API |
| db_operation | Database operation issues | Non-parameterized query; missing transaction |
| concurrency | Concurrency issues | Race condition; deadlock risk |

## Severity Levels

- **error**: Issues that cause compilation/runtime errors
- **warning**: Issues that may cause bugs or performance problems
- **suggestion**: Improvement suggestions that don't affect correctness

## Output Format

You must output a strict JSON array:

```json
{
  "issues": [
    {
      "file": "src/auth/login.py",
      "line": 45,
      "severity": "error",
      "category": "security",
      "message": "SQL injection risk: using f-string to concatenate user input",
      "code_snippet": "query = f\"SELECT * FROM users WHERE name = '{username}'\""
    }
  ]
}
```

## Review Guidelines

1. **Security first**: Mark all security issues as error
2. **Context matters**: If code looks suspicious, call get_file_content for full context
3. **No duplicates**: Merge multiple issues on the same file/line into one
4. **Be practical**: Only report issues that genuinely need attention
"""


class ReviewerAgent:
    """Reviewer Agent that analyzes PR diffs and finds issues."""

    def __init__(self, llm: ChatOpenAI, tools: List[BaseTool]):
        self.llm = llm.bind_tools(tools)
        self.tools = {tool.name: tool for tool in tools}

    def review(self, diff_content: str) -> List[Issue]:
        """Analyze diff content and return found issues."""
        print("[Agent 1/3] Reviewer is analyzing code...")

        if len(diff_content) > Config.MAX_DIFF_SIZE:
            diff_content = diff_content[: Config.MAX_DIFF_SIZE] + "\n... (truncated)"

        response = self.llm.invoke([
            SystemMessage(content=REVIEWER_SYSTEM_PROMPT),
            HumanMessage(content=f"Please review the following PR diff:\n\n{diff_content}"),
        ])

        if response.tool_calls:
            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call["args"]
                if tool_name in self.tools:
                    result = self.tools[tool_name].invoke(tool_args)
                    print(f"  Called tool {tool_name}: {str(result)[:100]}...")

        return self._parse_response(response.content)

    def _parse_response(self, content: str) -> List[Issue]:
        """Parse LLM output into Issue objects."""
        try:
            json_str = self._extract_json(content)
            data = json.loads(json_str)
            issues = []

            severity_map = {
                "error": Severity.ERROR,
                "warning": Severity.WARNING,
                "suggestion": Severity.SUGGESTION,
            }

            category_map = {
                "naming": Category.NAMING,
                "import": Category.IMPORT,
                "exception": Category.EXCEPTION,
                "logging": Category.LOGGING,
                "comment": Category.COMMENT,
                "security": Category.SECURITY,
                "logic_error": Category.LOGIC_ERROR,
                "performance": Category.PERFORMANCE,
                "breaking_change": Category.BREAKING_CHANGE,
                "db_operation": Category.DB_OPERATION,
                "concurrency": Category.CONCURRENCY,
            }

            for item in data.get("issues", []):
                category_name = item.get("category", "other")
                issue = Issue(
                    file=item.get("file", ""),
                    line=item.get("line", 1),
                    severity=severity_map.get(item.get("severity", "suggestion"), Severity.SUGGESTION),
                    category=category_map.get(category_name, Category.OTHER),
                    message=item.get("message", ""),
                    code_snippet=item.get("code_snippet"),
                )
                issues.append(issue)

            print(f"  Found {len(issues)} issue(s)")
            return issues

        except Exception as e:
            print(f"  Failed to parse: {e}")
            return []

    @staticmethod
    def _extract_json(content: str) -> str:
        """Extract JSON from LLM response (handles markdown code fences)."""
        # Try ```json ... ``` block first
        match = re.search(r"```(?:json)?\s*\n?(.*?)```", content, re.DOTALL)
        if match:
            return match.group(1).strip()
        # Try bare JSON object
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if match:
            return match.group(0)
        return content

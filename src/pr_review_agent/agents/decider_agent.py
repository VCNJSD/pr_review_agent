"""Decider Agent - determines whether to auto-fix."""

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from typing import Tuple
import json
import re

from ..models import Issue, Category
from ..config import Config


DECIDER_SYSTEM_PROMPT = """You are a decision expert Agent. Your role is to determine whether a code issue can be safely auto-fixed by AI.

## Decision Rules

### ✅ Can auto-fix

| Category | Condition |
|----------|-----------|
| naming | Renaming doesn't affect external callers |
| import | Adding import won't cause conflicts |
| exception | Missing try-catch with predictable exception type |
| logging | Log level or format doesn't meet standards |
| comment | Outdated or missing comments |
| whitespace | Spacing or indentation issues |

### ❌ Cannot auto-fix

| Category | Reason |
|----------|--------|
| security | Requires understanding business logic; auto-fix may introduce new vulnerabilities |
| logic_error | Requires understanding intent; AI cannot determine correct behavior |
| performance | Usually involves architectural decisions |
| breaking_change | Requires downstream impact assessment |
| db_operation | May cause data loss |
| concurrency | Complex, easy to introduce new bugs |

## Additional Criteria

1. **Fix certainty**: If the fix is 100% certain (e.g., adding an import), auto-fix
2. **Scope**: Single-file changes can auto-fix; multi-file changes need human review
3. **Confidence**: Only auto-fix when confidence > 90%

## Output Format

```json
{
    "auto_fixable": true,
    "reason": "Naming issue, renaming doesn't affect external callers",
    "confidence": 0.95
}
```
"""


class DeciderAgent:
    """Decider Agent that judges auto-fix viability."""

    def __init__(self, llm: ChatOpenAI):
        self.llm = llm

    def decide(self, issue: Issue) -> Tuple[bool, str]:
        """Determine if an issue can be auto-fixed."""
        print(f"  [Agent 3/3] Deciding: {issue.file}:{issue.line}")

        # Fast rule matching to reduce LLM calls
        if issue.category in (Category.NAMING, Category.IMPORT, Category.COMMENT):
            print(f"  Rule match: {issue.category.value} -> auto-fixable")
            return True, f"{issue.category.value} issue, safe to auto-fix"

        if issue.category in Config.HUMAN_REQUIRED_CATEGORIES:
            print(f"  Rule match: {issue.category.value} -> human review required")
            return False, f"{issue.category.value} issue, human review required"

        # Fall back to LLM decision
        prompt = (
            f"Issue info:\n"
            f"- Category: {issue.category.value}\n"
            f"- Severity: {issue.severity.value}\n"
            f"- Description: {issue.message}\n"
            f"- Fix code: {(issue.fix_code or 'N/A')[:500]}\n"
            f"- Fix explanation: {issue.fix_explanation or 'N/A'}\n\n"
            "Determine if this can be auto-fixed."
        )

        response = self.llm.invoke([
            SystemMessage(content=DECIDER_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])

        return self._parse_response(response.content)

    def _parse_response(self, content: str) -> Tuple[bool, str]:
        """Parse the decision result."""
        try:
            json_str = self._extract_json(content)
            data = json.loads(json_str)
            return data.get("auto_fixable", False), data.get("reason", "")
        except Exception as e:
            print(f"  Failed to parse decision: {e}")
            return False, "Decision failed, defaulting to human review required"

    @staticmethod
    def _extract_json(content: str) -> str:
        """Extract JSON from LLM response."""
        match = re.search(r"```(?:json)?\s*\n?(.*?)```", content, re.DOTALL)
        if match:
            return match.group(1).strip()
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if match:
            return match.group(0)
        return content

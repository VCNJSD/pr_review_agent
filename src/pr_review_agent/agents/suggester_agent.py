"""Suggester Agent - generates fix suggestions."""

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from typing import Tuple, Optional
import json
import re

from ..models import Issue


SUGGESTER_SYSTEM_PROMPT = """You are a code fix expert Agent. Your role is to generate specific fix suggestions for identified code issues.

## Fix Principles

1. **Preserve style**: Keep original indentation style (spaces/tabs, indent width)
2. **Minimal change**: Only modify the problematic part, don't refactor unrelated code
3. **Readability first**: Fixed code should be clearer than the original
4. **Don't introduce new issues**: Ensure the fix doesn't break existing functionality

## Output Format

You must output strict JSON:

```json
{
    "fix_code": "Fixed code snippet here",
    "explanation": "Brief explanation (one sentence)"
}
```

## Notes

- If the issue cannot be safely fixed (e.g., logic error), set fix_code to "MANUAL_REVIEW_REQUIRED"
- Include necessary import statements in the fix code
- Keep explanations under 30 characters
"""


class SuggesterAgent:
    """Suggester Agent that generates fix suggestions."""

    def __init__(self, llm: ChatOpenAI):
        self.llm = llm

    def suggest(self, issue: Issue, context: str = "") -> Tuple[Optional[str], Optional[str]]:
        """Generate a fix suggestion for the given issue."""
        print(f"  [Agent 2/3] Generating fix: {issue.file}:{issue.line}")

        prompt = (
            f"Category: {issue.category.value}\n"
            f"Severity: {issue.severity.value}\n"
            f"Description: {issue.message}\n\n"
            f"Relevant code:\n```\n{issue.code_snippet or '(no code snippet)'}\n```\n\n"
            f"{context if context else '(no extra context)'}\n\n"
            "Please generate the fix code."
        )

        response = self.llm.invoke([
            SystemMessage(content=SUGGESTER_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])

        return self._parse_response(response.content)

    def _parse_response(self, content: str) -> Tuple[Optional[str], Optional[str]]:
        """Parse the fix suggestion from LLM response."""
        try:
            json_str = self._extract_json(content)
            data = json.loads(json_str)
            fix_code = data.get("fix_code")
            explanation = data.get("explanation")

            if fix_code == "MANUAL_REVIEW_REQUIRED":
                return None, explanation

            return fix_code, explanation
        except Exception as e:
            print(f"  Failed to parse fix: {e}")
            return None, None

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

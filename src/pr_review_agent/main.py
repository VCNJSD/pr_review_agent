"""Main entry point."""

import argparse
import sys

from .config import Config
from .models import ReviewContext
from .workflow.orchestrator import ReviewOrchestrator
from .tools.github_tools import get_pr_diff, post_pr_comment


def main():
    parser = argparse.ArgumentParser(
        description="PR Review Agent - Multi-agent code review assistant"
    )
    parser.add_argument("--repo", required=True, help="Repository name, e.g. owner/repo")
    parser.add_argument("--pr", type=int, required=True, help="PR number")
    parser.add_argument("--model", default=Config.DEFAULT_MODEL, help="OpenAI model")
    parser.add_argument("--no-auto", action="store_true", help="Disable auto-fix")
    args = parser.parse_args()

    if not Config.GITHUB_TOKEN or not Config.OPENAI_API_KEY:
        print("Set GITHUB_TOKEN and OPENAI_API_KEY in your .env file")
        sys.exit(1)

    if args.no_auto:
        Config.AUTO_FIX_ENABLED = False

    print(f"Starting PR Review Agent")
    print(f"  Repo: {args.repo}")
    print(f"  PR: #{args.pr}")
    print(f"  Model: {args.model}")
    print(f"  Auto-fix: {'enabled' if Config.AUTO_FIX_ENABLED else 'disabled'}")

    diff_content = get_pr_diff.invoke({"repo_name": args.repo, "pr_number": args.pr})
    if not diff_content:
        print("Failed to get diff content")
        sys.exit(1)

    context = ReviewContext(
        repo_name=args.repo,
        pr_number=args.pr,
        pr_title="",
        pr_description="",
        diff_content=diff_content,
        changed_files=[],
        base_branch="",
        head_branch="",
    )

    orchestrator = ReviewOrchestrator(args.model)
    report = orchestrator.run(context)

    comment = orchestrator.generate_comment(report)
    post_pr_comment.invoke({
        "repo_name": args.repo,
        "pr_number": args.pr,
        "comment": comment,
    })

    print(f"Review complete! Comment posted to PR #{args.pr}")


if __name__ == "__main__":
    main()

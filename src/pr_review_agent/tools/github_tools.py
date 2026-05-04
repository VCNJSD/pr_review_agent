"""GitHub operation tools - callable by agents."""

from langchain.tools import tool
from typing import Optional
from github import Github
import os
import requests


@tool
def get_pr_diff(repo_name: str, pr_number: int) -> str:
    """
    Get the diff content of a specified PR.

    Args:
        repo_name: Repository name, format "owner/repo"
        pr_number: PR number

    Returns:
        PR diff text content
    """
    token = os.getenv("GITHUB_TOKEN")
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3.diff",
    }
    url = f"https://api.github.com/repos/{repo_name}/pulls/{pr_number}"
    response = requests.get(url, headers=headers)
    return response.text


@tool
def post_pr_comment(repo_name: str, pr_number: int, comment: str) -> str:
    """
    Publish a comment on a PR.

    Args:
        repo_name: Repository name, format "owner/repo"
        pr_number: PR number
        comment: Comment content

    Returns:
        Operation result
    """
    token = os.getenv("GITHUB_TOKEN")
    g = Github(token)
    repo = g.get_repo(repo_name)
    pr = repo.get_pull(pr_number)
    pr.create_issue_comment(comment)
    return f"Comment posted to PR #{pr_number}"


@tool
def get_file_content(repo_name: str, file_path: str, branch: str) -> str:
    """
    Get the content of a file in the repository.

    Args:
        repo_name: Repository name
        file_path: File path
        branch: Branch name

    Returns:
        File content
    """
    token = os.getenv("GITHUB_TOKEN")
    g = Github(token)
    repo = g.get_repo(repo_name)
    try:
        content = repo.get_contents(file_path, ref=branch)
        return content.decoded_content.decode("utf-8")
    except Exception as e:
        return f"Failed to get file content: {e}"


@tool
def create_fix_pr(repo_name: str, pr_number: int, fix_branch: str, fix_description: str) -> str:
    """
    Create a fix PR targeting the original PR's branch.

    Args:
        repo_name: Repository name
        pr_number: Original PR number
        fix_branch: Fix branch name
        fix_description: Fix description

    Returns:
        New PR number
    """
    token = os.getenv("GITHUB_TOKEN")
    g = Github(token)
    repo = g.get_repo(repo_name)
    original_pr = repo.get_pull(pr_number)

    try:
        new_pr = repo.create_pull(
            title=f"[AI Fix] Auto-fix for #{pr_number}",
            body=fix_description,
            head=fix_branch,
            base=original_pr.head.ref,
        )
        return f"Created fix PR: #{new_pr.number}"
    except Exception as e:
        return f"Failed to create fix PR: {e}"

import httpx
import os
import re
from dotenv import load_dotenv

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28"
}


def parse_pr_url(pr_url: str) -> tuple[str, str, int]:
    """
    Parse GitHub PR URL into owner, repo, pr_number.
    https://github.com/owner/repo/pull/123
    → ("owner", "repo", 123)
    """
    pattern = r"github\.com/([^/]+)/([^/]+)/pull/(\d+)"
    match = re.search(pattern, pr_url)
    if not match:
        raise ValueError(f"Invalid GitHub PR URL: {pr_url}")
    owner, repo, pr_number = match.groups()
    return owner, repo, int(pr_number)


async def fetch_pr_details(owner: str, repo: str, pr_number: int) -> dict:
    """
    Fetch PR metadata — title, author, files changed etc.
    Like calling GitHub API: GET /repos/{owner}/{repo}/pulls/{pr_number}
    """
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"

    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=HEADERS)
        response.raise_for_status()
        return response.json()


async def fetch_pr_diff(owner: str, repo: str, pr_number: int) -> str:
    """
    Fetch the actual code diff of the PR.
    This is what we'll send to the AI for review.
    """
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"
    headers = {**HEADERS, "Accept": "application/vnd.github.diff"}

    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=headers)
        response.raise_for_status()
        return response.text


async def fetch_pr_files(owner: str, repo: str, pr_number: int) -> list[dict]:
    """
    Fetch list of files changed in the PR.
    """
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files"

    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=HEADERS)
        response.raise_for_status()
        return response.json()


async def get_full_pr(pr_url: str) -> dict:
    """
    Main function — fetches everything we need about a PR.
    Returns combined data ready for AI review.
    """
    owner, repo, pr_number = parse_pr_url(pr_url)

    # Fetch in parallel — like Promise.all in JS
    import asyncio
    details, diff, files = await asyncio.gather(
        fetch_pr_details(owner, repo, pr_number),
        fetch_pr_diff(owner, repo, pr_number),
        fetch_pr_files(owner, repo, pr_number)
    )

    return {
        "title": details["title"],
        "author": details["user"]["login"],
        "description": details.get("body") or "No description provided",
        "files_changed": details["changed_files"],
        "additions": details["additions"],
        "deletions": details["deletions"],
        "diff": diff[:8000],  # cap at 8000 chars to stay within token limits
        "files": [f["filename"] for f in files]
    }

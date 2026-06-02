import json
from services.ai import chat
from schemas.pr_review import PRReviewResponse, CodeIssue


REVIEW_SYSTEM_PROMPT = """
You are an expert code reviewer with 15+ years of experience.
You review pull requests and provide structured, actionable feedback.
You focus on: bugs, security issues, performance, code quality, and best practices.
You are direct, constructive, and specific. You always suggest improvements.
You MUST respond ONLY with valid JSON — no markdown, no explanation outside the JSON.
"""


def build_review_prompt(pr_data: dict, focus: str = None) -> str:
    focus_instruction = f"Focus especially on: {focus}" if focus else "Review all aspects thoroughly."

    return f"""Review this Pull Request and respond with ONLY a JSON object.

PR TITLE: {pr_data['title']}
AUTHOR: {pr_data['author']}
DESCRIPTION: {pr_data['description']}
FILES CHANGED: {pr_data['files_changed']}
ADDITIONS: {pr_data['additions']} lines
DELETIONS: {pr_data['deletions']} lines
FILES: {', '.join(pr_data['files'])}

{focus_instruction}

CODE DIFF:
{pr_data['diff']}

Respond with ONLY this JSON structure:
{{
  "summary": "2-3 sentence overall assessment of this PR",
  "overall_score": <integer 1-10>,
  "approved": <true if score >= 7, false otherwise>,
  "issues": [
    {{
      "severity": "critical|warning|suggestion",
      "file": "filename where issue exists",
      "description": "clear description of the issue",
      "suggestion": "specific actionable fix"
    }}
  ]
}}

Rules:
- overall_score: 1-10 (10 = perfect, 7+ = approvable)
- severity critical: bugs, security holes, data loss risk
- severity warning: performance issues, bad practices
- severity suggestion: style, minor improvements
- Be specific — mention actual variable/function names from the diff
- issues array can be empty if code is excellent
- Return ONLY the JSON object, nothing else"""


async def review_pr(pr_url: str, focus: str = None) -> PRReviewResponse:
    """
    Main function — takes PR URL, returns structured review.
    """
    from services.github import get_full_pr

    # Step 1: Fetch PR data from GitHub
    pr_data = await get_full_pr(pr_url)

    # Step 2: Build prompt and get AI review
    prompt = build_review_prompt(pr_data, focus)
    raw_review = chat(
        messages=[{"role": "user", "content": prompt}],
        system=REVIEW_SYSTEM_PROMPT
    )

    # Step 3: Parse JSON response
    try:
        # Clean response in case AI adds backticks
        clean = raw_review.strip().strip("```json").strip("```").strip()
        review_data = json.loads(clean)
    except json.JSONDecodeError:
        # Fallback if AI doesn't return clean JSON
        review_data = {
            "summary": raw_review,
            "overall_score": 5,
            "approved": False,
            "issues": []
        }

    # Step 4: Build structured response
    return PRReviewResponse(
        pr_title=pr_data["title"],
        pr_author=pr_data["author"],
        files_changed=pr_data["files_changed"],
        summary=review_data["summary"],
        overall_score=review_data["overall_score"],
        approved=review_data["approved"],
        issues=[CodeIssue(**issue) for issue in review_data.get("issues", [])]
    )

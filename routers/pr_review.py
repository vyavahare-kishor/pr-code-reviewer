from fastapi import APIRouter, HTTPException
from schemas.pr_review import PRReviewRequest, PRReviewResponse
from services.pr_reviewer import review_pr

router = APIRouter(prefix="/pr-review", tags=["PR Reviewer"])


@router.post("/", response_model=PRReviewResponse)
async def review_pull_request(request: PRReviewRequest):
    """
    AI-powered PR code reviewer.
    Provide a GitHub PR URL and get a structured code review.
    """
    try:
        review = await review_pr(request.pr_url, request.focus)
        return review
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Review failed: {str(e)}")

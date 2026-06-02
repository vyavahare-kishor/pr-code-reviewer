from fastapi import FastAPI
from routers import pr_review

app = FastAPI(title="PR Code Reviewer")

app.include_router(pr_review.router)


@app.get("/")
def read_root():
    return {"message": "Welcome to the PR Code Reviewer API!"}

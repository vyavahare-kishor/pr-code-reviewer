# 🤖 AI PR Code Reviewer

> An intelligent Pull Request reviewer powered by LLaMA 3.3 (via Groq) and FastAPI. Drop a GitHub PR URL — get a structured, actionable code review in seconds.

![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat-square&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green?style=flat-square&logo=fastapi)
![Groq](https://img.shields.io/badge/LLM-Groq%20%7C%20LLaMA%203.3-orange?style=flat-square)
![Docker](https://img.shields.io/badge/Docker-ready-blue?style=flat-square&logo=docker)

---

## 🎯 What It Does

Every engineering team reviews PRs manually. This API automates that with AI.

Give it any GitHub PR URL → it fetches the diff → sends it to an LLM → returns a **structured review** with severity-ranked issues, suggestions, and an approval decision.

```json
POST /pr-review/
{
  "pr_url": "https://github.com/owner/repo/pull/42",
  "focus": "security and performance"
}
```

```json
{
  "pr_title": "Add user authentication",
  "pr_author": "kishor-dev",
  "files_changed": 4,
  "summary": "This PR implements JWT-based auth. Logic is sound but has a SQL injection risk and missing rate limiting on the login endpoint.",
  "overall_score": 6,
  "approved": false,
  "issues": [
    {
      "severity": "critical",
      "file": "app/auth/login.py",
      "description": "Raw SQL query on line 34 is vulnerable to SQL injection",
      "suggestion": "Use parameterized queries: db.execute('SELECT * FROM users WHERE email = ?', [email])"
    },
    {
      "severity": "warning",
      "file": "app/routes/auth.py",
      "description": "No rate limiting on /login endpoint — vulnerable to brute force",
      "suggestion": "Add slowapi rate limiter: @limiter.limit('5/minute')"
    }
  ]
}
```

---

## ✨ Features

- **Structured AI Review** — severity-ranked issues (critical / warning / suggestion)
- **Parallel GitHub API calls** — fetches PR details, diff, and files concurrently with `asyncio.gather`
- **Focused reviews** — optionally target specific concerns (security, performance, code quality)
- **Approval decision** — automated go/no-go based on AI score
- **Streaming support** — SSE streaming endpoint for real-time AI responses
- **Auto Swagger docs** — interactive API docs at `/docs`
- **Provider-agnostic AI layer** — swap LLM providers in one file

---

## 🏗️ Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│   Client    │────▶│   FastAPI    │────▶│  GitHub API     │
│             │     │   Router     │     │  (PR diff/meta) │
└─────────────┘     └──────┬───────┘     └─────────────────┘
                           │
                    ┌──────▼───────┐     ┌─────────────────┐
                    │  PR Reviewer │────▶│   Groq API      │
                    │  Service     │     │   LLaMA 3.3 70B │
                    └──────-───────┘     └─────────────────┘
```

**Key design decisions:**

- **Service layer pattern** — AI provider, GitHub client, and business logic are fully decoupled. Swapped from Anthropic → Gemini → Groq without touching any router or schema.
- **Async all the way** — GitHub API calls run in parallel using `asyncio.gather`, cutting fetch time by ~60%.
- **Pydantic schemas** — strict input/output validation with auto-generated OpenAPI docs.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- [Groq API key](https://console.groq.com) (free)
- [GitHub Personal Access Token](https://github.com/settings/tokens)

### Installation

```bash
# Clone the repo
git clone https://github.com/yourusername/ai-pr-reviewer
cd ai-pr-reviewer

# Install uv (Python package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv venv
source .venv/bin/activate
uv install
```

### Configuration

```bash
cp .env.example .env
```

Edit `.env`:
```bash
GROQ_API_KEY=your_groq_api_key_here
GITHUB_TOKEN=your_github_token_here
```

### Run

```bash
uvicorn main:app --reload
```

Open **http://localhost:8000/docs** — Swagger UI ready. 🎉

---

## 📡 API Reference

### `POST /pr-review/`
AI-powered code review for any GitHub PR.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `pr_url` | string | ✅ | Full GitHub PR URL |
| `focus` | string | ❌ | e.g. `"security"`, `"performance"`, `"all"` |

**Response:**

| Field | Type | Description |
|-------|------|-------------|
| `pr_title` | string | PR title from GitHub |
| `pr_author` | string | GitHub username |
| `files_changed` | int | Number of files changed |
| `summary` | string | 2-3 sentence AI assessment |
| `overall_score` | int | 1–10 quality score |
| `approved` | bool | `true` if score ≥ 7 |
| `issues` | array | Ranked list of issues |

**Issue severity levels:**
- `critical` — bugs, security holes, data loss risk
- `warning` — performance issues, bad practices
- `suggestion` — style, minor improvements

---

### `POST /ai/chat`
General AI chat endpoint.

```json
{
  "messages": [{"role": "user", "content": "Your message"}],
  "system": "Optional system prompt"
}
```

### `POST /ai/chat/stream`
Same as above but streams response chunks via SSE.

---

## 🗂️ Project Structure

```
ai-pr-reviewer/
├── main.py                  # App entry point, router registration
├── schemas/
│   ├── __init__.py
│   └── pr_review.py         # PR review schemas
├── routers/
│   ├── ai.py                # Chat + streaming endpoints
│   └── pr_review.py         # PR review endpoint
├── services/
│   ├── ai.py                # LLM provider (Groq/LLaMA)
│   ├── github.py            # GitHub API client
│   └── pr_reviewer.py       # Core review orchestration
├── .env.example
└── pyproject.toml
```

---

## 🧠 Technical Highlights

**Async parallel fetching**
```python
# Fetches PR details, diff, and file list concurrently
details, diff, files = await asyncio.gather(
    fetch_pr_details(owner, repo, pr_number),
    fetch_pr_diff(owner, repo, pr_number),
    fetch_pr_files(owner, repo, pr_number)
)
```

**Structured JSON output from LLM**
```python
# Forces LLM to return strict JSON — parsed into Pydantic models
review_data = json.loads(clean_response)
return PRReviewResponse(
    issues=[CodeIssue(**issue) for issue in review_data["issues"]]
)
```

**Provider-agnostic AI service**
```python
# Swap LLM providers by editing ONE file — services/ai.py
# Went from Anthropic → Gemini → Groq without touching routers
```

---

## 🗺️ Roadmap

- [ ] GitHub webhook integration — auto-review on PR open
- [ ] Persist reviews to PostgreSQL — review history per repo
- [ ] Multi-file context — send full file content, not just diff
- [ ] Comment posting — post AI review directly as GitHub PR comment
- [ ] Auth middleware — API key protection
- [ ] Docker + Railway deployment

---

## 👨‍💻 Author

**Kishor Vyavahare**
Senior Software Engineer → AI Native Engineer

11+ years backend engineering (Ruby on Rails, PostgreSQL, AWS).
Now building AI-powered systems with Python, FastAPI, and LLMs.

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-blue?style=flat-square&logo=linkedin)](https://linkedin.com/in/vyavahare-kishor)
[![GitHub](https://img.shields.io/badge/GitHub-Follow-black?style=flat-square&logo=github)](https://github.com/vyavahare-kishor)

---

## 📄 License

MIT License — use it, fork it, and build on it.

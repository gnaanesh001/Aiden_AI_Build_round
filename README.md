# CommunityConnect

> AI-powered community engagement platform – upload engagement CSVs, analyze patterns, and get actionable Gemini-driven recommendations.

**Work in progress** – see the milestone plan in the architecture proposal.

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+ (for frontend, M3+)
- (Optional) Docker & Docker Compose

### Without Docker

```bash
# 1. Create and activate a virtual environment
python -m venv venv
# Windows: venv\Scripts\activate
# Linux/macOS: source venv/bin/activate

# 2. Install backend dependencies
cd backend
pip install -e ".[dev]"

# 3. Copy and configure environment
cp ../.env.example .env
# Edit .env to set GEMINI_API_KEY (optional – app works without it)

# 4. Run the backend
uvicorn app.main:app --reload --port 8000

# 5. Verify
curl http://localhost:8000/api/health
```

### With Docker
```bash
docker compose up --build
```

## Architecture

*Full architecture diagram, methodology docs, and trade-offs will be added as milestones land.*

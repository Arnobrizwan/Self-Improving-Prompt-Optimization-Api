# Self-Improving Prompt Optimization API

> **Prototype.** A portfolio project, not a deployed service. [![CI](https://github.com/Arnobrizwan/Self-Improving-Prompt-Optimization-Api/actions/workflows/ci.yml/badge.svg)](https://github.com/Arnobrizwan/Self-Improving-Prompt-Optimization-Api/actions/workflows/ci.yml)

An API for versioned prompt management. Each new prompt revision is evaluated against the current one, including a blinded LLM judge, before it can be promoted, and every promotion can be rolled back. In short, CI/CD for prompts. This is a prototype, not a deployed service.

## Problem Statement

Production LLM systems require prompt engineering that evolves with real-world usage, but current approaches lack:
- **Version control** for prompts (no Git-like tracking)
- **Automated testing** against real datasets
- **Systematic improvement** based on failure analysis
- **Transparency** into why prompts change and their impact
- **Safety guardrails** to prevent regressions

This system provides "CI/CD for prompts" - treating prompts as versioned, testable artifacts that improve automatically while maintaining auditability and safety.

## Features

- **Versioned Prompt Management**: Git-like versioning with semantic versioning, lineage tracking, and diffs
- **Automated Evaluation**: Multi-dimensional evaluation with deterministic validators and LLM-based judges
- **Self-Improvement Loop**: Automated failure analysis, candidate generation, A/B testing, and promotion
- **Blinded Evaluation**: Prevents evaluation leakage by keeping judge LLM unaware of candidate identity
- **Multi-Dimensional Metrics**: Correctness, format adherence, verbosity, safety, and consistency
- **Transparency Tooling**: Diffs, changelogs, metric deltas, and natural language explanations
- **Operational controls**: Authentication, rate limiting, cost limits and rollback

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)
- PostgreSQL 15+ (or use Docker)
- Redis (or use Docker)

### Setup

1. Clone the repository:
```bash
git clone https://github.com/Arnobrizwan/Self-Improving-Prompt-Optimization-Api.git
cd Self-Improving-Prompt-Optimization-Api
```

2. Copy environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys and configuration
```

3. Start services with Docker Compose:
```bash
docker-compose up -d
```

4. Run database migrations:
```bash
docker-compose exec api alembic upgrade head
```

5. Access the API:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Local Development

1. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up database:
```bash
# Ensure PostgreSQL is running
createdb promptopt_db
```

4. Run migrations:
```bash
alembic upgrade head
```

5. Run the application:
```bash
uvicorn src.main:app --reload
```

## Architecture

The system consists of:
- **API Layer**: FastAPI endpoints for prompts, evaluations, improvements, inference, and transparency
- **Core Services**: Prompt manager, evaluation manager, improvement manager, promotion manager, cache manager
- **Data Layer**: PostgreSQL for structured data, Redis for caching
- **External Services**: OpenAI and Anthropic APIs for LLM calls

## API Endpoints

### Prompts
- `POST /api/v1/prompts` - Create new prompt
- `GET /api/v1/prompts/{id}/versions` - List versions
- `GET /api/v1/prompts/{id}/versions/{version}` - Get specific version
- `POST /api/v1/prompts/{id}/promote` - Promote version to active
- `GET /api/v1/prompts/{id}/diff/{v1}/{v2}` - Show diff between versions

### Evaluations
- `POST /api/v1/evaluations` - Run evaluation
- `GET /api/v1/evaluations/{id}` - Get results
- `GET /api/v1/evaluations/{id}/breakdown` - Per-case breakdown
- `GET /api/v1/prompts/{id}/evaluations` - All evaluations for prompt

### Improvements
- `POST /api/v1/improvements/analyze` - Analyze failures
- `POST /api/v1/improvements/generate` - Generate candidates
- `POST /api/v1/improvements/evaluate` - Run A/B test
- `POST /api/v1/improvements/promote` - Promote version
- `GET /api/v1/improvements/history` - Improvement history

### Transparency
- `GET /api/v1/prompts/{id}/changelog` - Version changelog
- `GET /api/v1/prompts/{id}/metrics/delta` - Metric comparisons
- `GET /api/v1/prompts/{id}/explanation/{version}` - Promotion explanation
- `GET /api/v1/prompts/{id}/regressions` - Regression reports

## Configuration

Configuration is managed through:
- Environment variables (`.env` file)
- YAML configuration files (`config/promotion_rules.yaml`, `config/judge_prompts.yaml`)

Key settings:
- `DEFAULT_MIN_IMPROVEMENT_THRESHOLD`: Minimum improvement required for promotion (default: 0.05 = 5%)
- `DEFAULT_MIN_FORMAT_PASS_RATE`: Minimum format compliance (default: 0.95 = 95%)
- `MAX_COST_PER_IMPROVEMENT_CYCLE`: Cost limit per improvement cycle
- `JUDGE_MODEL`: Model used for blinded evaluation

## Testing

Run tests:
```bash
pytest
```

With coverage:
```bash
pytest --cov=src --cov-report=html
```

## License

[Add your license here]

## Contributing

[Add contribution guidelines here]


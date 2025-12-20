# Demo Guide

## Problem Statement

Production LLM systems require prompt engineering that evolves with real-world usage, but current approaches lack:
- **Version control** for prompts (no Git-like tracking)
- **Automated testing** against real datasets
- **Systematic improvement** based on failure analysis
- **Transparency** into why prompts change and their impact
- **Safety guardrails** to prevent regressions

## Solution

This system provides "CI/CD for prompts" - treating prompts as versioned, testable artifacts that improve automatically while maintaining auditability and safety.

### Key Features

1. **Versioned Prompt Management**: Git-like versioning with semantic versioning, lineage tracking, and diffs
2. **Automated Evaluation**: Multi-dimensional evaluation with deterministic validators and LLM-based judges
3. **Self-Improvement Loop**: Automated failure analysis, candidate generation, A/B testing, and promotion
4. **Blinded Evaluation**: Prevents evaluation leakage by keeping judge LLM unaware of candidate identity
5. **Multi-Dimensional Metrics**: Correctness, format adherence, verbosity, safety, and consistency
6. **Transparency Tooling**: Diffs, changelogs, metric deltas, and natural language explanations

## Demo Flow

### 1. Setup

```bash
# Start services
docker-compose up -d

# Run migrations
docker-compose exec api alembic upgrade head

# Setup demo data
python scripts/demo_setup.py
```

### 2. Create and Evaluate Initial Prompt

```bash
# Create a prompt
curl -X POST "http://localhost:8000/api/v1/prompts" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "math_assistant",
    "template": "Answer this math question: {question}",
    "input_schema": {
      "type": "object",
      "properties": {"question": {"type": "string"}}
    }
  }'

# Create dataset (or use example)
curl -X POST "http://localhost:8000/api/v1/evaluations/datasets" \
  -H "Content-Type: application/json" \
  -d @datasets/examples/math_qa.json

# Run evaluation
curl -X POST "http://localhost:8000/api/v1/evaluations" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt_version_id": 1,
    "dataset_id": 1
  }'
```

### 3. Run Improvement Cycle

```bash
# Trigger improvement cycle
curl -X POST "http://localhost:8000/api/v1/improvements/cycles" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt_id": 1,
    "dataset_id": 1
  }'

# Check cycle status
curl "http://localhost:8000/api/v1/improvements/cycles/1"
```

The improvement cycle will:
1. Analyze failures from the evaluation
2. Generate a candidate prompt revision
3. Run A/B evaluation
4. Make promotion decision based on guardrails
5. Promote if improvement threshold is met

### 4. View Transparency Features

```bash
# View changelog
curl "http://localhost:8000/api/v1/transparency/prompts/1/changelog"

# Compare metrics
curl "http://localhost:8000/api/v1/transparency/prompts/1/metrics/delta?version1=1.0.0&version2=1.1.0"

# Get explanation
curl "http://localhost:8000/api/v1/transparency/prompts/1/explanation/1.1.0"

# Check for regressions
curl "http://localhost:8000/api/v1/transparency/prompts/1/regressions"
```

### 5. Use Inference API

```bash
# Generate response
curl -X POST "http://localhost:8000/api/v1/inference" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt_id": 1,
    "input_data": {"question": "What is 2+2?"}
  }'
```

## Key Points for Demo Video

1. **Problem**: Show the pain points - no version control, manual testing, no systematic improvement
2. **Solution**: Demonstrate the full cycle:
   - Create prompt → Evaluate → Improve → Promote
3. **Transparency**: Show diffs, changelogs, and explanations
4. **Safety**: Highlight guardrails preventing regressions
5. **Automation**: Emphasize the self-improving nature

## Visual Flow

```
Create Prompt (v1.0.0)
    ↓
Run Evaluation
    ↓
Analyze Failures
    ↓
Generate Candidate (v1.1.0)
    ↓
A/B Evaluation
    ↓
Check Guardrails
    ↓
[Promote if improved] OR [Reject]
    ↓
View Transparency (diffs, metrics, explanations)
```

## Talking Points

- "This is CI/CD for prompts - treating prompts as versioned, testable artifacts"
- "The system automatically analyzes failures and generates improvements"
- "Blinded evaluation prevents overfitting and evaluation leakage"
- "Guardrails ensure we never regress on critical cases"
- "Full transparency with diffs, changelogs, and natural language explanations"


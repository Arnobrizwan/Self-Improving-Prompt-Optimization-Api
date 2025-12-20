# API Documentation

## Overview

The Self-Improving Prompt Optimization API provides endpoints for managing prompts, running evaluations, and automating prompt improvement cycles.

## Base URL

```
http://localhost:8000/api/v1
```

## Authentication

Currently, the API does not require authentication for demo purposes. In production, JWT tokens should be used.

## Endpoints

### Prompts

#### Create Prompt
```http
POST /prompts
Content-Type: application/json

{
  "name": "math_assistant",
  "description": "A helpful math assistant",
  "template": "Answer: {question}",
  "input_schema": {
    "type": "object",
    "properties": {
      "question": {"type": "string"}
    }
  },
  "output_schema": {
    "type": "object",
    "properties": {
      "answer": {"type": "string"}
    }
  }
}
```

#### List Prompts
```http
GET /prompts?skip=0&limit=100
```

#### Get Prompt
```http
GET /prompts/{prompt_id}
```

#### Create Version
```http
POST /prompts/{prompt_id}/versions
Content-Type: application/json

{
  "template": "Updated template: {question}",
  "version": "1.1.0",
  "status": "draft"
}
```

#### List Versions
```http
GET /prompts/{prompt_id}/versions
```

#### Get Version
```http
GET /prompts/{prompt_id}/versions/{version}
```

#### Promote Version
```http
POST /prompts/{prompt_id}/versions/{version}/promote
Content-Type: application/json

{
  "reason": "Improved performance by 10%"
}
```

#### Get Diff
```http
GET /prompts/{prompt_id}/diff/{version1}/{version2}
```

### Evaluations

#### Create Dataset
```http
POST /evaluations/datasets
Content-Type: application/json

{
  "name": "math_qa",
  "description": "Math question dataset",
  "test_cases": [
    {
      "input": {"question": "What is 2+2?"},
      "expected_output": {"answer": "4"}
    }
  ]
}
```

#### Run Evaluation
```http
POST /evaluations
Content-Type: application/json

{
  "prompt_version_id": 1,
  "dataset_id": 1,
  "dimensions": ["correctness", "format_adherence"],
  "provider_type": "openai",
  "model": "gpt-3.5-turbo"
}
```

#### Get Evaluation
```http
GET /evaluations/{run_id}
```

#### Get Evaluation Breakdown
```http
GET /evaluations/{run_id}/breakdown
```

### Improvements

#### Run Improvement Cycle
```http
POST /improvements/cycles
Content-Type: application/json

{
  "prompt_id": 1,
  "dataset_id": 1,
  "created_by": "user@example.com"
}
```

#### Get Improvement Cycle
```http
GET /improvements/cycles/{cycle_id}
```

#### List Improvement Cycles
```http
GET /improvements/cycles?prompt_id=1
```

### Inference

#### Generate Response
```http
POST /inference
Content-Type: application/json

{
  "prompt_id": 1,
  "version": "1.0.0",
  "input_data": {"question": "What is 2+2?"},
  "provider_type": "openai",
  "model": "gpt-3.5-turbo"
}
```

### Transparency

#### Get Changelog
```http
GET /transparency/prompts/{prompt_id}/changelog
```

#### Get Metrics Delta
```http
GET /transparency/prompts/{prompt_id}/metrics/delta?version1=1.0.0&version2=1.1.0
```

#### Get Explanation
```http
GET /transparency/prompts/{prompt_id}/explanation/{version}
```

#### Get Regressions
```http
GET /transparency/prompts/{prompt_id}/regressions
```

## Example Workflow

1. **Create a prompt:**
```bash
curl -X POST "http://localhost:8000/api/v1/prompts" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "math_assistant",
    "template": "Answer: {question}",
    "input_schema": {"type": "object", "properties": {"question": {"type": "string"}}}
  }'
```

2. **Create a dataset:**
```bash
curl -X POST "http://localhost:8000/api/v1/evaluations/datasets" \
  -H "Content-Type: application/json" \
  -d @datasets/examples/math_qa.json
```

3. **Run evaluation:**
```bash
curl -X POST "http://localhost:8000/api/v1/evaluations" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt_version_id": 1,
    "dataset_id": 1
  }'
```

4. **Run improvement cycle:**
```bash
curl -X POST "http://localhost:8000/api/v1/improvements/cycles" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt_id": 1,
    "dataset_id": 1
  }'
```

5. **Check results:**
```bash
curl "http://localhost:8000/api/v1/improvements/cycles/1"
```

## Error Responses

All errors follow this format:

```json
{
  "detail": "Error message here"
}
```

Common status codes:
- `400`: Bad Request
- `404`: Not Found
- `500`: Internal Server Error


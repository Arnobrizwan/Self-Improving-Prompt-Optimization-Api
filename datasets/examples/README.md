# Example Datasets

This directory contains example evaluation datasets for testing and demonstration.

## Math QA Dataset

A simple math question-answering dataset with arithmetic, algebra, and geometry problems.

## Sentiment Analysis Dataset

A sentiment analysis dataset with positive, negative, and neutral examples.

## Loading Datasets

You can load these datasets using the API:

```bash
curl -X POST "http://localhost:8000/api/v1/evaluations/datasets" \
  -H "Content-Type: application/json" \
  -d @math_qa.json
```

Or use the Python client:

```python
import json
import requests

with open("datasets/examples/math_qa.json") as f:
    dataset_data = json.load(f)

response = requests.post(
    "http://localhost:8000/api/v1/evaluations/datasets",
    json=dataset_data
)
```


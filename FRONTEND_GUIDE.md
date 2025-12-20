# Frontend Testing Guide

## Quick Start

The frontend is now running! Access it at:

**http://localhost:3000**

## Features Available

### 1. Prompt Management
- **View All Prompts**: See all created prompts in a grid view
- **Create New Prompt**: Fill out a form to create prompts with templates and schemas
- **View Prompt Details**: Click any prompt to see full details

### 2. Version Control
- **View Versions**: See all versions of a prompt
- **View Version Details**: Click to see template, schemas, and metadata
- **Promote Versions**: Promote any version to active status

### 3. Evaluation
- **Create Dataset**: Automatically create sample test datasets
- **Run Evaluation**: Execute evaluations on prompts
- **View Results**: See scores, metrics, and pass/fail counts

### 4. Self-Improvement
- **Run Improvement Cycle**: Trigger automated prompt improvement
- **View History**: See all improvement cycles and their results
- **Track Decisions**: See which versions were promoted or rejected

### 5. Transparency
- **Changelog**: View version history and changes
- **Metrics**: Compare performance across versions

## Testing Workflow

1. **Create a Prompt**:
   - Click "Create Prompt"
   - Fill in name, description, and template
   - Example template: `You are a helpful assistant. Answer: {question}`

2. **Run Evaluation**:
   - Select your prompt
   - Go to "Evaluate" tab
   - Click "Create Sample Dataset"
   - Click "Run Evaluation"
   - Wait for results

3. **Improve Prompt**:
   - Go to "Improve" tab
   - Click "Run Improvement Cycle"
   - System will analyze failures, generate improvements, and test
   - View the decision (promoted/rejected)

4. **View Versions**:
   - Go to "Versions" tab
   - See all versions and their status
   - Promote versions if needed

## API Connection

The frontend connects to the API at `http://localhost:8000/api/v1`

Make sure your backend API is running:
```bash
# In the project root
source venv/bin/activate
uvicorn src.main:app --reload
```

## Troubleshooting

- **CORS Errors**: The API should have CORS enabled for localhost:3000
- **Connection Failed**: Ensure the backend API is running on port 8000
- **No Data**: Create some prompts first using the "Create Prompt" button

## Next Steps

1. Create your first prompt
2. Run an evaluation
3. Trigger an improvement cycle
4. Watch the system automatically improve your prompts!


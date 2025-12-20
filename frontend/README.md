# Prompt Optimization API - Frontend

React frontend for testing and interacting with the Self-Improving Prompt Optimization API.

## Features

- **Prompt Management**: Create, view, and manage prompts
- **Version Control**: View prompt versions and promote them
- **Evaluation**: Run evaluations on prompts with test datasets
- **Self-Improvement**: Trigger improvement cycles to automatically enhance prompts
- **Transparency**: View changelogs and metrics

## Setup

1. Install dependencies:
```bash
cd frontend
npm install
```

2. Start the development server:
```bash
npm start
```

The app will open at http://localhost:3000

## Configuration

The frontend is configured to connect to the API at `http://localhost:8000/api/v1` by default.

To change the API URL, create a `.env` file:
```
REACT_APP_API_URL=http://localhost:8000/api/v1
```

## Usage

1. **Create a Prompt**: Click "Create Prompt" and fill in the form
2. **View Prompts**: Browse all prompts in the main list
3. **Run Evaluation**: Select a prompt, go to "Evaluate" tab, create dataset and run evaluation
4. **Improve Prompt**: Go to "Improve" tab and trigger an improvement cycle
5. **View Versions**: Check the "Versions" tab to see all prompt versions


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

## Deployment to Netlify

### Prerequisites
1. Create a Netlify account at https://www.netlify.com
2. Install Netlify CLI (optional): `npm install -g netlify-cli`

### Deployment Steps

#### Option 1: Deploy via Netlify Dashboard
1. Build the frontend:
   ```bash
   cd frontend
   npm install
   npm run build
   ```
2. Go to https://app.netlify.com
3. Click "Add new site" → "Deploy manually"
4. Drag and drop the `frontend/build` folder
5. Go to Site settings → Environment variables
6. Add `REACT_APP_API_URL` with your production API URL (e.g., `https://your-api-domain.com/api/v1`)

#### Option 2: Deploy via Netlify CLI
1. Install Netlify CLI: `npm install -g netlify-cli`
2. Login: `netlify login`
3. Deploy:
   ```bash
   cd frontend
   npm install
   npm run build
   netlify deploy --prod --dir=build
   ```
4. Set environment variable:
   ```bash
   netlify env:set REACT_APP_API_URL https://your-api-domain.com/api/v1
   ```

#### Option 3: Connect GitHub Repository
1. Go to https://app.netlify.com
2. Click "Add new site" → "Import an existing project"
3. Connect your GitHub repository
4. Configure build settings:
   - Base directory: `frontend`
   - Build command: `npm run build`
   - Publish directory: `frontend/build`
5. Add environment variable:
   - Key: `REACT_APP_API_URL`
   - Value: Your production API URL (e.g., `https://your-api-domain.com/api/v1`)

### Important Notes
- **REACT_APP_API_URL** must be set in Netlify's environment variables
- The `netlify.toml` file is already configured for SPA routing
- After deployment, update your API CORS settings to allow your Netlify domain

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


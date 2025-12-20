import React, { useState, useEffect } from 'react';
import { promptsAPI, evaluationsAPI } from '../services/api';

function EvaluationPanel({ prompt, onSwitchTab }) {
  const [dataset, setDataset] = useState({ test_cases: [] });
  const [evaluation, setEvaluation] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [activeVersion, setActiveVersion] = useState(null);

  // Check for active version on mount and when prompt changes
  useEffect(() => {
    const checkActiveVersion = async () => {
      // First check if prompt has current_version
      if (prompt.current_version) {
        setActiveVersion(prompt.current_version);
        return;
      }
      
      // If not, check versions list for active version
      try {
        const versionsResponse = await promptsAPI.listVersions(prompt.id);
        const versions = versionsResponse.data;
        const active = versions.find(v => v.status === 'active');
        if (active) {
          setActiveVersion(active.version);
        } else if (versions.length > 0) {
          // Use first available version
          setActiveVersion(versions[0].version);
        }
      } catch (err) {
        console.error('Failed to check versions:', err);
        // Don't set error state here, just log it
        // The component will show "No Active Version" message
      }
    };
    
    checkActiveVersion();
  }, [prompt.id, prompt.current_version]);

  const sampleDataset = {
    name: `eval_${prompt.name}_${Date.now()}`,
    description: `Evaluation dataset for ${prompt.name}`,
    test_cases: [
      {
        input: { question: "What is 2+2?" },
        expected_output: { answer: "4" },
        rubric: { correctness: true, format_adherence: true }
      },
      {
        input: { question: "What is 10*5?" },
        expected_output: { answer: "50" },
        rubric: { correctness: true, format_adherence: true }
      }
    ]
  };

  const handleCreateDataset = async () => {
    try {
      setLoading(true);
      const response = await evaluationsAPI.createDataset(sampleDataset);
      setDataset(response.data);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRunEvaluation = async () => {
    // Use activeVersion state or fallback to prompt.current_version
    const versionToUse = activeVersion || prompt.current_version;
    
    if (!versionToUse) {
      setError('No version found. Please create a version first in the Versions tab.');
      return;
    }

    try {
      setLoading(true);
      const versionResponse = await promptsAPI.getVersion(prompt.id, versionToUse);
      const versionId = versionResponse.data.id;

      const response = await evaluationsAPI.runEvaluation({
        prompt_version_id: versionId,
        dataset_id: dataset.id,
        provider_type: 'openai',
      });

      // Poll for completion
      const pollInterval = setInterval(async () => {
        try {
          const statusResponse = await evaluationsAPI.getEvaluation(response.data.id);
          if (statusResponse.data.status === 'completed') {
            clearInterval(pollInterval);
            setEvaluation(statusResponse.data);
            setLoading(false);
          } else if (statusResponse.data.status === 'failed') {
            clearInterval(pollInterval);
            setError('Evaluation failed');
            setLoading(false);
          }
        } catch (err) {
          clearInterval(pollInterval);
          setError(err.message);
          setLoading(false);
        }
      }, 2000);
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
      setLoading(false);
    }
  };

  return (
    <div className="evaluation-panel">
      <h3>Run Evaluation</h3>
      {error && <div className="error">{error}</div>}

      {!activeVersion && (
        <div className="evaluation-step" style={{ borderLeftColor: '#ffc107' }}>
          <div className="step-header">
            <span className="step-number" style={{ background: '#ffc107' }}>!</span>
            <h4>No Active Version</h4>
          </div>
          <p className="step-description">
            This prompt doesn't have an active version. You need to create and promote a version first.
          </p>
          <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
            <button 
              className="btn btn-warning" 
              onClick={() => {
                if (onSwitchTab) {
                  onSwitchTab('versions');
                } else {
                  alert('Please go to the Versions tab to create or promote a version first.');
                }
              }}
            >
              Go to Versions Tab
            </button>
          </div>
        </div>
      )}

      {activeVersion && !dataset.id && (
        <div className="evaluation-step">
          <div className="step-header">
            <span className="step-number">1</span>
            <h4>Create Test Dataset</h4>
          </div>
          <p className="step-description">Create a test dataset with sample test cases to evaluate your prompt.</p>
          <button 
            className="btn btn-primary btn-large" 
            onClick={handleCreateDataset}
            disabled={loading}
          >
            {loading ? 'Creating Dataset...' : 'Create Sample Dataset'}
          </button>
        </div>
      )}

      {activeVersion && dataset.id && !evaluation && (
        <div className="evaluation-step">
          <div className="step-header">
            <span className="step-number step-complete">✓</span>
            <h4>Dataset Created</h4>
          </div>
          <p className="step-description">Dataset: <strong>{dataset.name}</strong></p>
          <div className="step-header" style={{ marginTop: '2rem' }}>
            <span className="step-number">2</span>
            <h4>Run Evaluation</h4>
          </div>
          <p className="step-description">Run the evaluation against the test dataset to see how your prompt performs.</p>
          <button 
            className="btn btn-success btn-large" 
            onClick={handleRunEvaluation}
            disabled={loading}
          >
            {loading ? 'Running Evaluation...' : 'Run Evaluation'}
          </button>
        </div>
      )}

      {evaluation && (
        <div>
          <h4>Evaluation Results</h4>
          <div className="grid">
            <div className="metric-card">
              <h4>Overall Score</h4>
              <div className="value">{(evaluation.overall_score * 100).toFixed(1)}%</div>
            </div>
            <div className="metric-card">
              <h4>Passed</h4>
              <div className="value">{evaluation.passed_test_cases}</div>
            </div>
            <div className="metric-card">
              <h4>Failed</h4>
              <div className="value">{evaluation.failed_test_cases}</div>
            </div>
          </div>
          {evaluation.metrics && (
            <div style={{ marginTop: '1rem' }}>
              <h4>Dimension Scores</h4>
              <div className="code-block">
                <pre>{JSON.stringify(evaluation.metrics, null, 2)}</pre>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default EvaluationPanel;


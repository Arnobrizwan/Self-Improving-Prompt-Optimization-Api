import React, { useState, useEffect } from 'react';
import { improvementsAPI, evaluationsAPI, promptsAPI } from '../services/api';

function ImprovementPanel({ prompt, onSwitchTab }) {
  const [cycles, setCycles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [datasetId, setDatasetId] = useState(null);
  const [hasActiveVersion, setHasActiveVersion] = useState(false);

  const loadCycles = async () => {
    try {
      const response = await improvementsAPI.listCycles(prompt.id);
      setCycles(response.data);
    } catch (err) {
      console.error('Failed to load cycles:', err);
    }
  };

  const loadDataset = async () => {
    try {
      const response = await evaluationsAPI.getPromptEvaluations(prompt.id);
      if (response.data.length > 0) {
        setDatasetId(response.data[0].dataset_id);
      }
    } catch (err) {
      console.error('Failed to load dataset:', err);
    }
  };

  useEffect(() => {
    loadCycles();
    loadDataset();
    checkActiveVersion();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [prompt.id]);

  const checkActiveVersion = async () => {
    // Check if prompt has current_version
    if (prompt.current_version) {
      setHasActiveVersion(true);
      return;
    }
    
    // If not, check versions list for active version
    try {
      const versionsResponse = await promptsAPI.listVersions(prompt.id);
      const versions = versionsResponse.data;
      const active = versions.find(v => v.status === 'active');
      setHasActiveVersion(!!active);
    } catch (err) {
      console.error('Failed to check versions:', err);
      setHasActiveVersion(false);
    }
  };

  const handleRunImprovement = async () => {
    if (!datasetId) {
      setError('Please run an evaluation first to create a dataset.');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      const response = await improvementsAPI.runCycle({
        prompt_id: prompt.id,
        dataset_id: datasetId,
      });

      // Poll for completion
      const pollInterval = setInterval(async () => {
        try {
          const statusResponse = await improvementsAPI.getCycle(response.data.id);
          if (statusResponse.data.status === 'completed') {
            clearInterval(pollInterval);
            await loadCycles();
            setLoading(false);
            alert(`Improvement cycle completed! Decision: ${statusResponse.data.promotion_decision}`);
          } else if (statusResponse.data.status === 'failed') {
            clearInterval(pollInterval);
            setError('Improvement cycle failed');
            setLoading(false);
          }
        } catch (err) {
          clearInterval(pollInterval);
          setError(err.message);
          setLoading(false);
        }
      }, 3000);
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
      setLoading(false);
    }
  };

  return (
    <div>
      <h3>Self-Improvement Cycle</h3>
      {error && <div className="error">{error}</div>}

      {!hasActiveVersion && (
        <div className="evaluation-step" style={{ borderLeftColor: '#ffc107', marginBottom: '2rem' }}>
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

      {hasActiveVersion && (
        <div style={{ marginBottom: '2rem' }}>
          <button 
            className="btn btn-primary" 
            onClick={handleRunImprovement}
            disabled={loading || !datasetId}
          >
            {loading ? 'Running Improvement Cycle...' : 'Run Improvement Cycle'}
          </button>
          {!datasetId && (
            <p style={{ color: '#666', marginTop: '0.5rem' }}>
              Note: Run an evaluation first to create a dataset.
            </p>
          )}
        </div>
      )}

      {cycles.length > 0 && (
        <div>
          <h4>Improvement History</h4>
          <table className="table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Status</th>
                <th>Decision</th>
                <th>Started</th>
              </tr>
            </thead>
            <tbody>
              {cycles.map((cycle) => (
                <tr key={cycle.id}>
                  <td>{cycle.id}</td>
                  <td>
                    <span className={`badge ${
                      cycle.status === 'completed' ? 'badge-success' :
                      cycle.status === 'failed' ? 'badge-danger' :
                      'badge-warning'
                    }`}>
                      {cycle.status}
                    </span>
                  </td>
                  <td>{cycle.promotion_decision || 'N/A'}</td>
                  <td>{new Date(cycle.started_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default ImprovementPanel;


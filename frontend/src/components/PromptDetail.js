import React, { useState, useEffect } from 'react';
import { promptsAPI, transparencyAPI } from '../services/api';
import EvaluationPanel from './EvaluationPanel';
import ImprovementPanel from './ImprovementPanel';

function PromptDetail({ prompt, onBack, onSelectPrompt }) {
  const [versions, setVersions] = useState([]);
  const [selectedVersion, setSelectedVersion] = useState(null);
  const [activeTab, setActiveTab] = useState('overview');
  const [changelog, setChangelog] = useState(null);

  const loadVersions = async () => {
    try {
      const response = await promptsAPI.listVersions(prompt.id);
      setVersions(response.data);
      if (response.data.length > 0 && !selectedVersion) {
        setSelectedVersion(response.data[0]);
      }
    } catch (err) {
      console.error('Failed to load versions:', err);
    }
  };

  const loadChangelog = async () => {
    try {
      const response = await transparencyAPI.getChangelog(prompt.id);
      setChangelog(response.data);
    } catch (err) {
      console.error('Failed to load changelog:', err);
    }
  };

  useEffect(() => {
    loadVersions();
    loadChangelog();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [prompt.id]);


  const handlePromote = async (version) => {
    if (!window.confirm(`Promote version ${version.version} to active?`)) return;
    
    try {
      await promptsAPI.promoteVersion(prompt.id, version.version, 'Promoted via UI');
      await loadVersions();
      alert('Version promoted successfully!');
    } catch (err) {
      alert('Error: ' + (err.response?.data?.detail || err.message));
    }
  };

  return (
    <div>
      <button className="btn btn-secondary" onClick={onBack}>← Back to List</button>
      
      <div className="card" style={{ marginTop: '1rem' }}>
        <h2>{prompt.name}</h2>
        <p style={{ color: '#666', marginBottom: '1rem' }}>{prompt.description || 'No description'}</p>
        <div>
          <span className="badge badge-info">Current Version: {prompt.current_version || 'N/A'}</span>
          <span className="badge badge-success">ID: {prompt.id}</span>
        </div>
      </div>

      <div className="card">
        <div className="tabs">
          <button 
            className={`tab ${activeTab === 'overview' ? 'active' : ''}`}
            onClick={() => setActiveTab('overview')}
          >
            Overview
          </button>
          <button 
            className={`tab ${activeTab === 'versions' ? 'active' : ''}`}
            onClick={() => setActiveTab('versions')}
          >
            Versions
          </button>
          <button 
            className={`tab ${activeTab === 'evaluate' ? 'active' : ''}`}
            onClick={() => setActiveTab('evaluate')}
          >
            Evaluate
          </button>
          <button 
            className={`tab ${activeTab === 'improve' ? 'active' : ''}`}
            onClick={() => setActiveTab('improve')}
          >
            Improve
          </button>
          <button 
            className={`tab ${activeTab === 'transparency' ? 'active' : ''}`}
            onClick={() => setActiveTab('transparency')}
          >
            Transparency
          </button>
        </div>

        <div className="tab-content">
          {activeTab === 'overview' && (
            <div>
              <h3>Prompt Information</h3>
              {selectedVersion && (
                <div>
                  <h4>Template (Version {selectedVersion.version}):</h4>
                  <div className="code-block">{selectedVersion.template}</div>
                </div>
              )}
            </div>
          )}

          {activeTab === 'versions' && (
            <div>
              <h3>Versions</h3>
              <table className="table">
                <thead>
                  <tr>
                    <th>Version</th>
                    <th>Status</th>
                    <th>Created</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {versions.map((v) => (
                    <tr key={v.id}>
                      <td>{v.version}</td>
                      <td>
                        <span className={`badge ${
                          v.status === 'active' ? 'badge-success' :
                          v.status === 'deprecated' ? 'badge-danger' :
                          'badge-warning'
                        }`}>
                          {v.status}
                        </span>
                      </td>
                      <td>{new Date(v.created_at).toLocaleDateString()}</td>
                      <td>
                        <button 
                          className="btn btn-sm btn-primary"
                          onClick={() => {
                            promptsAPI.getVersion(prompt.id, v.version).then(res => {
                              setSelectedVersion(res.data);
                              setActiveTab('overview');
                            });
                          }}
                        >
                          View
                        </button>
                        {v.status !== 'active' && (
                          <button 
                            className="btn btn-sm btn-success"
                            onClick={() => handlePromote(v)}
                          >
                            Promote
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {activeTab === 'evaluate' && (
            <EvaluationPanel prompt={prompt} />
          )}

          {activeTab === 'improve' && (
            <ImprovementPanel prompt={prompt} />
          )}

          {activeTab === 'transparency' && (
            <div>
              <h3>Transparency</h3>
              {changelog && (
                <div>
                  <h4>Changelog</h4>
                  <div className="code-block">
                    <pre>{JSON.stringify(changelog, null, 2)}</pre>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default PromptDetail;


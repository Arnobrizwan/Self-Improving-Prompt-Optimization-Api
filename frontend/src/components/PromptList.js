import React, { useState, useEffect } from 'react';
import { promptsAPI } from '../services/api';

function PromptList({ onSelectPrompt }) {
  const [prompts, setPrompts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadPrompts();
  }, []);

  const loadPrompts = async () => {
    try {
      setLoading(true);
      const response = await promptsAPI.list();
      setPrompts(response.data);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="loading">Loading prompts...</div>;
  if (error) return <div className="error">Error: {error}</div>;

  return (
    <div className="card">
      <h2>Prompts</h2>
      {prompts.length === 0 ? (
        <p>No prompts found. Create your first prompt!</p>
      ) : (
        <div className="grid">
          {prompts.map((prompt) => (
            <div 
              key={prompt.id} 
              className="card prompt-card"
              style={{ cursor: 'pointer', padding: '1.5rem' }}
              onClick={() => onSelectPrompt(prompt)}
            >
              <h3 className="prompt-name" title={prompt.name}>{prompt.name}</h3>
              <p className="prompt-description" title={prompt.description || 'No description'}>
                {prompt.description || 'No description'}
              </p>
              <div className="prompt-badges">
                <span className="badge badge-info">Version: {prompt.current_version || 'N/A'}</span>
                <span className="badge badge-success">ID: {prompt.id}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default PromptList;


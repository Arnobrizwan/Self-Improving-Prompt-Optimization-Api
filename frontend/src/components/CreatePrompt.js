import React, { useState } from 'react';
import { promptsAPI } from '../services/api';

function CreatePrompt({ onCreated }) {
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    template: '',
    input_schema: '',
    output_schema: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setSuccess(null);

    try {
      const data = {
        name: formData.name,
        description: formData.description,
        template: formData.template,
        input_schema: formData.input_schema ? JSON.parse(formData.input_schema) : null,
        output_schema: formData.output_schema ? JSON.parse(formData.output_schema) : null,
      };

      const response = await promptsAPI.create(data);
      setSuccess('Prompt created successfully!');
      setTimeout(() => {
        onCreated(response.data);
      }, 1000);
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card">
      <h2>Create New Prompt</h2>
      {error && <div className="error">{error}</div>}
      {success && <div className="success">{success}</div>}
      
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label>Name *</label>
          <input
            type="text"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            required
            placeholder="e.g., math_assistant"
          />
        </div>

        <div className="form-group">
          <label>Description</label>
          <textarea
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            placeholder="Describe what this prompt does..."
          />
        </div>

        <div className="form-group">
          <label>Template *</label>
          <textarea
            value={formData.template}
            onChange={(e) => setFormData({ ...formData, template: e.target.value })}
            required
            placeholder="You are a helpful assistant. Answer: {question}"
          />
        </div>

        <div className="form-group">
          <label>Input Schema (JSON)</label>
          <textarea
            value={formData.input_schema}
            onChange={(e) => setFormData({ ...formData, input_schema: e.target.value })}
            placeholder='{"type": "object", "properties": {"question": {"type": "string"}}}'
          />
        </div>

        <div className="form-group">
          <label>Output Schema (JSON)</label>
          <textarea
            value={formData.output_schema}
            onChange={(e) => setFormData({ ...formData, output_schema: e.target.value })}
            placeholder='{"type": "object", "properties": {"answer": {"type": "string"}}}'
          />
        </div>

        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? 'Creating...' : 'Create Prompt'}
        </button>
      </form>
    </div>
  );
}

export default CreatePrompt;


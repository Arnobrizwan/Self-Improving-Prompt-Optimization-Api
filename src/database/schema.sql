-- Database schema for Self-Improving Prompt Optimization API

-- Prompts table: Core prompt data
CREATE TABLE IF NOT EXISTS prompts (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    current_version VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(name)
);

-- Prompt versions: Version history with templates and schemas
CREATE TABLE IF NOT EXISTS prompt_versions (
    id SERIAL PRIMARY KEY,
    prompt_id INTEGER NOT NULL REFERENCES prompts(id) ON DELETE CASCADE,
    version VARCHAR(50) NOT NULL,  -- Semantic versioning: major.minor.patch
    template TEXT NOT NULL,  -- Prompt template with variable placeholders
    input_schema JSONB,  -- JSON Schema for input validation
    output_schema JSONB,  -- JSON Schema for output validation
    status VARCHAR(20) NOT NULL DEFAULT 'draft',  -- draft, active, deprecated, experimental
    parent_version_id INTEGER REFERENCES prompt_versions(id),
    promotion_reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(255),
    metadata JSONB,  -- Additional metadata (tags, descriptions, etc.)
    UNIQUE(prompt_id, version)
);

-- Prompt lineage: Track parent-child relationships
CREATE TABLE IF NOT EXISTS prompt_lineage (
    id SERIAL PRIMARY KEY,
    parent_version_id INTEGER NOT NULL REFERENCES prompt_versions(id) ON DELETE CASCADE,
    child_version_id INTEGER NOT NULL REFERENCES prompt_versions(id) ON DELETE CASCADE,
    relationship_type VARCHAR(50) DEFAULT 'improvement',  -- improvement, rollback, fork
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(parent_version_id, child_version_id)
);

-- Prompt metadata: Tags, descriptions, custom fields
CREATE TABLE IF NOT EXISTS prompt_metadata (
    id SERIAL PRIMARY KEY,
    prompt_id INTEGER NOT NULL REFERENCES prompts(id) ON DELETE CASCADE,
    key VARCHAR(255) NOT NULL,
    value TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(prompt_id, key)
);

-- Evaluation datasets: Test case collections
CREATE TABLE IF NOT EXISTS evaluation_datasets (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    test_cases JSONB NOT NULL,  -- Array of test cases with inputs, expected outputs, rubrics
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(name)
);

-- Evaluation runs: Run metadata
CREATE TABLE IF NOT EXISTS evaluation_runs (
    id SERIAL PRIMARY KEY,
    prompt_version_id INTEGER NOT NULL REFERENCES prompt_versions(id) ON DELETE CASCADE,
    dataset_id INTEGER NOT NULL REFERENCES evaluation_datasets(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',  -- pending, running, completed, failed
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    total_test_cases INTEGER,
    passed_test_cases INTEGER,
    failed_test_cases INTEGER,
    overall_score NUMERIC(5, 4),  -- 0.0000 to 1.0000
    metadata JSONB,  -- Additional run metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Evaluation results: Per-case results
CREATE TABLE IF NOT EXISTS evaluation_results (
    id SERIAL PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES evaluation_runs(id) ON DELETE CASCADE,
    test_case_id INTEGER NOT NULL,  -- Index in the dataset's test_cases array
    input_data JSONB NOT NULL,
    expected_output JSONB,
    actual_output TEXT NOT NULL,
    scores JSONB NOT NULL,  -- {dimension: score} mapping
    passed BOOLEAN NOT NULL DEFAULT FALSE,
    error_message TEXT,
    execution_time_ms INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Evaluation metrics: Aggregated metrics per dimension
CREATE TABLE IF NOT EXISTS evaluation_metrics (
    id SERIAL PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES evaluation_runs(id) ON DELETE CASCADE,
    dimension VARCHAR(50) NOT NULL,  -- correctness, format_adherence, verbosity, safety, consistency
    score NUMERIC(5, 4) NOT NULL,  -- 0.0000 to 1.0000
    metadata JSONB,  -- Additional dimension-specific metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(run_id, dimension)
);

-- Improvement cycles: Track improvement attempts
CREATE TABLE IF NOT EXISTS improvement_cycles (
    id SERIAL PRIMARY KEY,
    prompt_id INTEGER NOT NULL REFERENCES prompts(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',  -- pending, analyzing, generating, evaluating, completed, failed
    baseline_version_id INTEGER NOT NULL REFERENCES prompt_versions(id),
    candidate_version_id INTEGER REFERENCES prompt_versions(id),
    analysis_result JSONB,  -- Failure analysis results
    generation_rationale TEXT,  -- Why the candidate was generated
    evaluation_result JSONB,  -- A/B evaluation results
    promotion_decision VARCHAR(20),  -- promoted, rejected, pending
    promotion_reason TEXT,
    cost_estimate NUMERIC(10, 4),  -- Estimated cost in USD
    actual_cost NUMERIC(10, 4),  -- Actual cost in USD
    started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP WITH TIME ZONE,
    created_by VARCHAR(255)
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_prompt_versions_prompt_id ON prompt_versions(prompt_id);
CREATE INDEX IF NOT EXISTS idx_prompt_versions_status ON prompt_versions(status);
CREATE INDEX IF NOT EXISTS idx_prompt_versions_version ON prompt_versions(version);
CREATE INDEX IF NOT EXISTS idx_prompt_lineage_parent ON prompt_lineage(parent_version_id);
CREATE INDEX IF NOT EXISTS idx_prompt_lineage_child ON prompt_lineage(child_version_id);
CREATE INDEX IF NOT EXISTS idx_evaluation_runs_prompt_version ON evaluation_runs(prompt_version_id);
CREATE INDEX IF NOT EXISTS idx_evaluation_runs_dataset ON evaluation_runs(dataset_id);
CREATE INDEX IF NOT EXISTS idx_evaluation_runs_status ON evaluation_runs(status);
CREATE INDEX IF NOT EXISTS idx_evaluation_results_run ON evaluation_results(run_id);
CREATE INDEX IF NOT EXISTS idx_evaluation_metrics_run ON evaluation_metrics(run_id);
CREATE INDEX IF NOT EXISTS idx_improvement_cycles_prompt ON improvement_cycles(prompt_id);
CREATE INDEX IF NOT EXISTS idx_improvement_cycles_status ON improvement_cycles(status);

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for updated_at
CREATE TRIGGER update_prompts_updated_at BEFORE UPDATE ON prompts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_evaluation_datasets_updated_at BEFORE UPDATE ON evaluation_datasets
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();


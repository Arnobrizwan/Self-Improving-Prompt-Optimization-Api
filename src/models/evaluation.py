"""SQLAlchemy models for evaluations."""
from sqlalchemy import Column, Integer, String, Text, ForeignKey, TIMESTAMP, Boolean, Numeric, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB
from src.database.connection import Base


class EvaluationDataset(Base):
    """Evaluation dataset - test case collections."""
    __tablename__ = "evaluation_datasets"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    description = Column(Text)
    test_cases = Column(JSONB, nullable=False)  # Array of test cases
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    evaluation_runs = relationship("EvaluationRun", back_populates="dataset")


class EvaluationRun(Base):
    """Evaluation run - run metadata."""
    __tablename__ = "evaluation_runs"
    
    id = Column(Integer, primary_key=True, index=True)
    prompt_version_id = Column(Integer, ForeignKey("prompt_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    dataset_id = Column(Integer, ForeignKey("evaluation_datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="pending", index=True)
    started_at = Column(TIMESTAMP(timezone=True))
    completed_at = Column(TIMESTAMP(timezone=True))
    total_test_cases = Column(Integer)
    passed_test_cases = Column(Integer)
    failed_test_cases = Column(Integer)
    overall_score = Column(Numeric(5, 4))  # 0.0000 to 1.0000
    metadata_json = Column("metadata", JSONB)  # Column name is "metadata" in DB, but attribute is metadata_json
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    
    # Relationships
    prompt_version = relationship("PromptVersion", back_populates="evaluation_runs")
    dataset = relationship("EvaluationDataset", back_populates="evaluation_runs")
    results = relationship("EvaluationResult", back_populates="run", cascade="all, delete-orphan")
    metrics = relationship("EvaluationMetric", back_populates="run", cascade="all, delete-orphan")


class EvaluationResult(Base):
    """Evaluation result - per-case results."""
    __tablename__ = "evaluation_results"
    
    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("evaluation_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    test_case_id = Column(Integer, nullable=False)  # Index in dataset's test_cases array
    input_data = Column(JSONB, nullable=False)
    expected_output = Column(JSONB)
    actual_output = Column(Text, nullable=False)
    scores = Column(JSONB, nullable=False)  # {dimension: score} mapping
    passed = Column(Boolean, nullable=False, default=False)
    error_message = Column(Text)
    execution_time_ms = Column(Integer)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    
    # Relationships
    run = relationship("EvaluationRun", back_populates="results")


class EvaluationMetric(Base):
    """Evaluation metric - aggregated metrics per dimension."""
    __tablename__ = "evaluation_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("evaluation_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    dimension = Column(String(50), nullable=False)  # correctness, format_adherence, etc.
    score = Column(Numeric(5, 4), nullable=False)  # 0.0000 to 1.0000
    metadata_json = Column("metadata", JSONB)  # Column name is "metadata" in DB, but attribute is metadata_json
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    
    # Relationships
    run = relationship("EvaluationRun", back_populates="metrics")
    
    __table_args__ = (
        {"extend_existing": True},
    )


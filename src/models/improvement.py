"""SQLAlchemy models for improvement cycles."""
from sqlalchemy import Column, Integer, String, ForeignKey, TIMESTAMP, Text, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB
from src.database.connection import Base


class ImprovementCycle(Base):
    """Improvement cycle - track improvement attempts."""
    __tablename__ = "improvement_cycles"
    
    id = Column(Integer, primary_key=True, index=True)
    prompt_id = Column(Integer, ForeignKey("prompts.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="pending", index=True)
    baseline_version_id = Column(Integer, ForeignKey("prompt_versions.id"), nullable=False)
    candidate_version_id = Column(Integer, ForeignKey("prompt_versions.id"))
    analysis_result = Column(JSONB)
    generation_rationale = Column(Text)
    evaluation_result = Column(JSONB)
    promotion_decision = Column(String(20))  # promoted, rejected, pending
    promotion_reason = Column(Text)
    cost_estimate = Column(Numeric(10, 4))
    actual_cost = Column(Numeric(10, 4))
    started_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    completed_at = Column(TIMESTAMP(timezone=True))
    created_by = Column(String(255))
    
    # Relationships
    prompt = relationship("Prompt", back_populates="improvement_cycles")
    baseline_version = relationship("PromptVersion", foreign_keys=[baseline_version_id])
    candidate_version = relationship("PromptVersion", foreign_keys=[candidate_version_id])


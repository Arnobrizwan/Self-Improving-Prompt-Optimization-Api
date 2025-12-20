"""SQLAlchemy models for prompts."""
from sqlalchemy import Column, Integer, String, Text, ForeignKey, TIMESTAMP, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB
from src.database.connection import Base
import semantic_version


class Prompt(Base):
    """Prompt model - core prompt data."""
    __tablename__ = "prompts"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    description = Column(Text)
    current_version = Column(String(50))
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    versions = relationship("PromptVersion", back_populates="prompt", cascade="all, delete-orphan")
    metadata_items = relationship("PromptMetadata", back_populates="prompt", cascade="all, delete-orphan")
    improvement_cycles = relationship("ImprovementCycle", back_populates="prompt")


class PromptVersion(Base):
    """Prompt version model - version history."""
    __tablename__ = "prompt_versions"
    
    id = Column(Integer, primary_key=True, index=True)
    prompt_id = Column(Integer, ForeignKey("prompts.id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(String(50), nullable=False, index=True)
    template = Column(Text, nullable=False)
    input_schema = Column(JSONB)
    output_schema = Column(JSONB)
    status = Column(String(20), nullable=False, default="draft", index=True)
    parent_version_id = Column(Integer, ForeignKey("prompt_versions.id"))
    promotion_reason = Column(Text)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    created_by = Column(String(255))
    metadata_json = Column("metadata", JSONB)  # Column name is "metadata" in DB, but attribute is metadata_json
    
    # Relationships
    prompt = relationship("Prompt", back_populates="versions")
    parent_version = relationship("PromptVersion", remote_side=[id], backref="child_versions")
    evaluation_runs = relationship("EvaluationRun", back_populates="prompt_version")
    
    def is_valid_version(self) -> bool:
        """Check if version string is valid semantic version."""
        try:
            semantic_version.Version(self.version)
            return True
        except ValueError:
            return False
    
    def get_next_version(self, version_type: str = "patch") -> str:
        """
        Get next version number.
        
        Args:
            version_type: 'major', 'minor', or 'patch'
            
        Returns:
            Next version string
        """
        try:
            current = semantic_version.Version(self.version)
            if version_type == "major":
                return str(current.next_major())
            elif version_type == "minor":
                return str(current.next_minor())
            else:
                return str(current.next_patch())
        except ValueError:
            return "1.0.0"


class PromptLineage(Base):
    """Prompt lineage - parent-child relationships."""
    __tablename__ = "prompt_lineage"
    
    id = Column(Integer, primary_key=True, index=True)
    parent_version_id = Column(Integer, ForeignKey("prompt_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    child_version_id = Column(Integer, ForeignKey("prompt_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    relationship_type = Column(String(50), default="improvement")
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    
    # Relationships
    parent_version = relationship("PromptVersion", foreign_keys=[parent_version_id])
    child_version = relationship("PromptVersion", foreign_keys=[child_version_id])


class PromptMetadata(Base):
    """Prompt metadata - tags, descriptions, custom fields."""
    __tablename__ = "prompt_metadata"
    
    id = Column(Integer, primary_key=True, index=True)
    prompt_id = Column(Integer, ForeignKey("prompts.id", ondelete="CASCADE"), nullable=False, index=True)
    key = Column(String(255), nullable=False)
    value = Column(Text)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    
    # Relationships
    prompt = relationship("Prompt", back_populates="metadata_items")


# Import other models for relationships
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from src.models.evaluation import EvaluationRun
    from src.models.improvement import ImprovementCycle
else:
    # Import at runtime to avoid circular imports
    pass


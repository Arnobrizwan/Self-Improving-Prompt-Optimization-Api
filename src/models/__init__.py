"""Models module - import all models here to ensure proper initialization."""
# Import in order to avoid circular dependencies
from src.models.prompt import Prompt, PromptVersion, PromptLineage, PromptMetadata
from src.models.evaluation import EvaluationDataset, EvaluationRun, EvaluationResult, EvaluationMetric
from src.models.improvement import ImprovementCycle

# Now set up relationships that require all models to be loaded
from sqlalchemy.orm import relationship

# Add improvement_cycles relationship to Prompt after ImprovementCycle is defined
if not hasattr(Prompt, 'improvement_cycles'):
    Prompt.improvement_cycles = relationship(
        "ImprovementCycle",
        back_populates="prompt",
        lazy="dynamic"
    )

__all__ = [
    "Prompt",
    "PromptVersion",
    "PromptLineage",
    "PromptMetadata",
    "EvaluationDataset",
    "EvaluationRun",
    "EvaluationResult",
    "EvaluationMetric",
    "ImprovementCycle",
]

"""Prompt manager - handles prompt versioning and CRUD operations."""
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import Optional, List, Dict, Any, Tuple
import semantic_version
import structlog
from src.models.prompt import Prompt, PromptVersion, PromptLineage, PromptMetadata
from src.utils.diff import generate_diff, format_diff_html, format_diff_unified, calculate_diff_stats

logger = structlog.get_logger()


class PromptManager:
    """Manages prompts and their versions."""
    
    def __init__(self, db: Session):
        """
        Initialize prompt manager.
        
        Args:
            db: Database session
        """
        self.db = db
    
    def create_prompt(
        self,
        name: str,
        description: Optional[str] = None,
        template: Optional[str] = None,
        input_schema: Optional[Dict[str, Any]] = None,
        output_schema: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        created_by: Optional[str] = None,
    ) -> Prompt:
        """
        Create a new prompt.
        
        Args:
            name: Prompt name (must be unique)
            description: Prompt description
            template: Initial prompt template
            input_schema: JSON Schema for input validation
            output_schema: JSON Schema for output validation
            metadata: Additional metadata
            created_by: User who created the prompt
            
        Returns:
            Created Prompt object
        """
        prompt = Prompt(name=name, description=description)
        self.db.add(prompt)
        self.db.flush()  # Get the ID
        
        # Create initial version if template provided
        if template:
            version = self.create_version(
                prompt_id=prompt.id,
                template=template,
                input_schema=input_schema,
                output_schema=output_schema,
                version="1.0.0",
                status="active",
                metadata=metadata,
                created_by=created_by,
            )
            prompt.current_version = version.version
        
        # Add metadata items if provided
        if metadata:
            for key, value in metadata.items():
                if key not in ["tags", "description"]:  # Reserved keys
                    meta = PromptMetadata(prompt_id=prompt.id, key=key, value=str(value))
                    self.db.add(meta)
        
        self.db.commit()
        self.db.refresh(prompt)
        
        logger.info("Created prompt", prompt_id=prompt.id, name=name)
        return prompt
    
    def get_prompt(self, prompt_id: int) -> Optional[Prompt]:
        """
        Get prompt by ID.
        
        Args:
            prompt_id: Prompt ID
            
        Returns:
            Prompt object or None
        """
        return self.db.query(Prompt).filter(Prompt.id == prompt_id).first()
    
    def get_prompt_by_name(self, name: str) -> Optional[Prompt]:
        """
        Get prompt by name.
        
        Args:
            name: Prompt name
            
        Returns:
            Prompt object or None
        """
        return self.db.query(Prompt).filter(Prompt.name == name).first()
    
    def list_prompts(self, skip: int = 0, limit: int = 100) -> List[Prompt]:
        """
        List all prompts.
        
        Args:
            skip: Number of prompts to skip
            limit: Maximum number of prompts to return
            
        Returns:
            List of Prompt objects
        """
        return self.db.query(Prompt).offset(skip).limit(limit).all()
    
    def create_version(
        self,
        prompt_id: int,
        template: str,
        version: Optional[str] = None,
        input_schema: Optional[Dict[str, Any]] = None,
        output_schema: Optional[Dict[str, Any]] = None,
        status: str = "draft",
        parent_version_id: Optional[int] = None,
        promotion_reason: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        created_by: Optional[str] = None,
    ) -> PromptVersion:
        """
        Create a new prompt version.
        
        Args:
            prompt_id: Parent prompt ID
            template: Prompt template
            version: Version string (auto-generated if not provided)
            input_schema: JSON Schema for input validation
            output_schema: JSON Schema for output validation
            status: Version status (draft, active, deprecated, experimental)
            parent_version_id: Parent version ID for lineage
            promotion_reason: Reason for promotion
            metadata: Additional metadata
            created_by: User who created the version
            
        Returns:
            Created PromptVersion object
        """
        prompt = self.get_prompt(prompt_id)
        if not prompt:
            raise ValueError(f"Prompt {prompt_id} not found")
        
        # Auto-generate version if not provided
        if not version:
            current_version = self.get_current_version(prompt_id)
            if current_version:
                version = current_version.get_next_version("patch")
            else:
                version = "1.0.0"
        
        # Validate version format
        try:
            semantic_version.Version(version)
        except ValueError:
            raise ValueError(f"Invalid version format: {version}. Use semantic versioning (e.g., 1.0.0)")
        
        # Validate template against input schema
        if input_schema:
            is_valid, error_msg = self.validate_template(template, input_schema)
            if not is_valid:
                raise ValueError(f"Template validation failed: {error_msg}")
        
        # Check if version already exists
        existing = self.db.query(PromptVersion).filter(
            and_(PromptVersion.prompt_id == prompt_id, PromptVersion.version == version)
        ).first()
        if existing:
            raise ValueError(f"Version {version} already exists for prompt {prompt_id}")
        
        version_obj = PromptVersion(
            prompt_id=prompt_id,
            version=version,
            template=template,
            input_schema=input_schema,
            output_schema=output_schema,
            status=status,
            parent_version_id=parent_version_id,
            promotion_reason=promotion_reason,
            metadata=metadata,
            created_by=created_by,
        )
        self.db.add(version_obj)
        self.db.flush()
        
        # Create lineage if parent version provided
        if parent_version_id:
            lineage = PromptLineage(
                parent_version_id=parent_version_id,
                child_version_id=version_obj.id,
                relationship_type="improvement",
            )
            self.db.add(lineage)
        
        # Update current version if status is active
        if status == "active":
            prompt.current_version = version
        
        self.db.commit()
        self.db.refresh(version_obj)
        
        logger.info("Created prompt version", prompt_id=prompt_id, version=version)
        return version_obj
    
    def get_version(self, prompt_id: int, version: str) -> Optional[PromptVersion]:
        """
        Get specific prompt version.
        
        Args:
            prompt_id: Prompt ID
            version: Version string
            
        Returns:
            PromptVersion object or None
        """
        return self.db.query(PromptVersion).filter(
            and_(PromptVersion.prompt_id == prompt_id, PromptVersion.version == version)
        ).first()
    
    def get_current_version(self, prompt_id: int) -> Optional[PromptVersion]:
        """
        Get current active version of a prompt.
        
        Args:
            prompt_id: Prompt ID
            
        Returns:
            PromptVersion object or None
        """
        prompt = self.get_prompt(prompt_id)
        if not prompt or not prompt.current_version:
            return None
        
        return self.get_version(prompt_id, prompt.current_version)
    
    def list_versions(self, prompt_id: int, skip: int = 0, limit: int = 100) -> List[PromptVersion]:
        """
        List all versions of a prompt.
        
        Args:
            prompt_id: Prompt ID
            skip: Number of versions to skip
            limit: Maximum number of versions to return
            
        Returns:
            List of PromptVersion objects
        """
        return self.db.query(PromptVersion).filter(
            PromptVersion.prompt_id == prompt_id
        ).order_by(PromptVersion.created_at.desc()).offset(skip).limit(limit).all()
    
    def promote_version(self, prompt_id: int, version: str, reason: Optional[str] = None) -> PromptVersion:
        """
        Promote a version to active status.
        
        Args:
            prompt_id: Prompt ID
            version: Version to promote
            reason: Reason for promotion
            
        Returns:
            Promoted PromptVersion object
        """
        version_obj = self.get_version(prompt_id, version)
        if not version_obj:
            raise ValueError(f"Version {version} not found for prompt {prompt_id}")
        
        # Deprecate current active version
        current = self.get_current_version(prompt_id)
        if current and current.id != version_obj.id:
            current.status = "deprecated"
        
        # Promote new version
        version_obj.status = "active"
        version_obj.promotion_reason = reason
        
        prompt = self.get_prompt(prompt_id)
        prompt.current_version = version
        
        self.db.commit()
        self.db.refresh(version_obj)
        
        logger.info("Promoted version", prompt_id=prompt_id, version=version, reason=reason)
        return version_obj
    
    def rollback_version(self, prompt_id: int, target_version: str, reason: Optional[str] = None) -> PromptVersion:
        """
        Rollback to a previous version (quick revert in production).
        
        Args:
            prompt_id: Prompt ID
            target_version: Version to rollback to
            reason: Reason for rollback (e.g., "Regression detected in production")
            
        Returns:
            Rolled back PromptVersion object
        """
        target_version_obj = self.get_version(prompt_id, target_version)
        if not target_version_obj:
            raise ValueError(f"Target version {target_version} not found for prompt {prompt_id}")
        
        current = self.get_current_version(prompt_id)
        if not current:
            raise ValueError(f"No active version found for prompt {prompt_id}")
        
        # Create rollback lineage entry
        from src.models.prompt import PromptLineage
        lineage = PromptLineage(
            parent_version_id=current.id,
            child_version_id=target_version_obj.id,
            relationship_type="rollback"
        )
        self.db.add(lineage)
        
        # Deprecate current version
        current.status = "deprecated"
        current.promotion_reason = f"Rolled back to {target_version}. Reason: {reason or 'Production rollback'}"
        
        # Activate target version
        target_version_obj.status = "active"
        rollback_reason = reason or f"Rollback from {current.version} due to production issues"
        target_version_obj.promotion_reason = rollback_reason
        
        prompt = self.get_prompt(prompt_id)
        prompt.current_version = target_version
        
        self.db.commit()
        self.db.refresh(target_version_obj)
        
        logger.warning("Rolled back version", 
                      prompt_id=prompt_id, 
                      from_version=current.version, 
                      to_version=target_version, 
                      reason=reason)
        return target_version_obj
    
    def get_diff(self, prompt_id: int, version1: str, version2: str) -> Dict[str, Any]:
        """
        Get diff between two versions.
        
        Args:
            prompt_id: Prompt ID
            version1: First version
            version2: Second version
            
        Returns:
            Dictionary with diff information
        """
        v1 = self.get_version(prompt_id, version1)
        v2 = self.get_version(prompt_id, version2)
        
        if not v1 or not v2:
            raise ValueError("One or both versions not found")
        
        diffs = generate_diff(v1.template, v2.template)
        stats = calculate_diff_stats(diffs)
        
        return {
            "version1": version1,
            "version2": version2,
            "diff": diffs,
            "html_diff": format_diff_html(diffs),
            "unified_diff": format_diff_unified(diffs),
            "stats": stats,
        }
    
    def get_lineage(self, prompt_id: int) -> Dict[str, Any]:
        """
        Get version lineage for a prompt.
        
        Args:
            prompt_id: Prompt ID
            
        Returns:
            Dictionary with lineage information including full version tree
        """
        versions = self.list_versions(prompt_id, limit=1000)
        version_map = {v.id: v for v in versions}
        
        lineage_entries = self.db.query(PromptLineage).filter(
            PromptLineage.parent_version_id.in_([v.id for v in versions])
        ).all()
        
        # Build tree structure
        tree = {}
        for version in versions:
            tree[version.id] = {
                "version": version.version,
                "status": version.status,
                "created_at": version.created_at.isoformat() if version.created_at else None,
                "parent_version_id": version.parent_version_id,
                "children": [],
                "metadata": version.metadata_json if hasattr(version, 'metadata_json') else version.metadata,
            }
        
        # Add child relationships
        for entry in lineage_entries:
            if entry.parent_version_id in tree and entry.child_version_id in tree:
                child_version = version_map[entry.child_version_id].version
                tree[entry.parent_version_id]["children"].append({
                    "version_id": entry.child_version_id,
                    "version": child_version,
                    "relationship_type": entry.relationship_type,
                })
        
        # Find root versions (no parent)
        root_versions = [
            v.id for v in versions
            if v.parent_version_id is None
        ]
        
        return {
            "prompt_id": prompt_id,
            "root_versions": root_versions,
            "version_tree": tree,
            "lineage_entries": [
                {
                    "parent": version_map[e.parent_version_id].version if e.parent_version_id in version_map else None,
                    "child": version_map[e.child_version_id].version if e.child_version_id in version_map else None,
                    "relationship": e.relationship_type,
                }
                for e in lineage_entries
            ],
        }
    
    def get_version_metadata(self, prompt_id: int, version: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata for a specific version.
        
        Args:
            prompt_id: Prompt ID
            version: Version string
            
        Returns:
            Dictionary with version metadata
        """
        version_obj = self.get_version(prompt_id, version)
        if not version_obj:
            return None
        
        # Get prompt metadata
        prompt_metadata = self.db.query(PromptMetadata).filter(
            PromptMetadata.prompt_id == prompt_id
        ).all()
        
        return {
            "version": version_obj.version,
            "status": version_obj.status,
            "created_at": version_obj.created_at.isoformat() if version_obj.created_at else None,
            "created_by": version_obj.created_by,
            "parent_version_id": version_obj.parent_version_id,
            "promotion_reason": version_obj.promotion_reason,
            "version_metadata": version_obj.metadata_json if hasattr(version_obj, 'metadata_json') else version_obj.metadata,
            "prompt_metadata": {m.key: m.value for m in prompt_metadata},
            "input_schema": version_obj.input_schema,
            "output_schema": version_obj.output_schema,
        }
    
    def validate_template(self, template: str, input_schema: Optional[Dict[str, Any]] = None) -> Tuple[bool, Optional[str]]:
        """
        Validate that template variables match input schema.
        
        Args:
            template: Template string
            input_schema: Optional input schema
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        from src.utils.schema_validator import extract_template_variables
        
        template_vars = set(extract_template_variables(template))
        
        if not input_schema:
            return True, None
        
        # Extract required and optional properties from schema
        schema_props = set()
        required_props = set()
        
        if "properties" in input_schema:
            schema_props = set(input_schema["properties"].keys())
        if "required" in input_schema:
            required_props = set(input_schema["required"])
        
        # Check if all template variables are in schema
        missing_in_schema = template_vars - schema_props
        if missing_in_schema:
            return False, f"Template variables not in schema: {', '.join(missing_in_schema)}"
        
        # Check if required schema properties are in template
        missing_in_template = required_props - template_vars
        if missing_in_template:
            return False, f"Required schema properties missing in template: {', '.join(missing_in_template)}"
        
        return True, None


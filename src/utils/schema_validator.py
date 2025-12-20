"""Schema validation utilities."""
import json
import jsonschema
from typing import Dict, Any, Optional, Tuple
from jsonschema import validate, ValidationError


def validate_input_schema(
    input_data: Dict[str, Any],
    schema: Optional[Dict[str, Any]]
) -> Tuple[bool, Optional[str]]:
    """
    Validate input data against JSON Schema.
    
    Args:
        input_data: Input data to validate
        schema: JSON Schema to validate against
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not schema:
        return True, None
    
    try:
        validate(instance=input_data, schema=schema)
        return True, None
    except ValidationError as e:
        return False, f"Input validation failed: {e.message}"
    except Exception as e:
        return False, f"Schema validation error: {str(e)}"


def validate_output_schema(
    output_data: Any,
    schema: Optional[Dict[str, Any]]
) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
    """
    Validate output data against JSON Schema.
    Tries to parse JSON if output is a string.
    
    Args:
        output_data: Output data to validate (string or dict)
        schema: JSON Schema to validate against
        
    Returns:
        Tuple of (is_valid, error_message, parsed_data)
    """
    if not schema:
        return True, None, output_data if isinstance(output_data, dict) else None
    
    # Try to parse JSON if output is a string
    parsed_data = output_data
    if isinstance(output_data, str):
        try:
            parsed_data = json.loads(output_data)
        except json.JSONDecodeError:
            return False, "Output is not valid JSON", None
    
    try:
        validate(instance=parsed_data, schema=schema)
        return True, None, parsed_data
    except ValidationError as e:
        return False, f"Output validation failed: {e.message}", parsed_data
    except Exception as e:
        return False, f"Schema validation error: {str(e)}", parsed_data


def extract_template_variables(template: str) -> list:
    """
    Extract variable names from a template string.
    
    Args:
        template: Template string with {variable} placeholders
        
    Returns:
        List of variable names
    """
    import re
    pattern = r'\{(\w+)\}'
    return re.findall(pattern, template)


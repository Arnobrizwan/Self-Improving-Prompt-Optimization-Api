"""Utilities for generating prompt diffs."""
from diff_match_patch import diff_match_patch
from typing import List, Tuple, Dict, Any


def generate_diff(text1: str, text2: str) -> List[Dict[str, Any]]:
    """
    Generate a diff between two text strings.
    
    Args:
        text1: Original text
        text2: Modified text
        
    Returns:
        List of diff operations with format: [{"operation": "="|"-"|"+", "text": str}, ...]
    """
    dmp = diff_match_patch()
    diffs = dmp.diff_main(text1, text2)
    dmp.diff_cleanupSemantic(diffs)
    
    result = []
    for op, text in diffs:
        if op == 0:  # Equal
            result.append({"operation": "=", "text": text})
        elif op == -1:  # Delete
            result.append({"operation": "-", "text": text})
        elif op == 1:  # Insert
            result.append({"operation": "+", "text": text})
    
    return result


def format_diff_html(diffs: List[Dict[str, Any]]) -> str:
    """
    Format diff as HTML with color coding.
    
    Args:
        diffs: List of diff operations
        
    Returns:
        HTML formatted diff string
    """
    html = []
    for diff in diffs:
        op = diff["operation"]
        text = diff["text"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        
        if op == "=":
            html.append(f'<span style="color: #333;">{text}</span>')
        elif op == "-":
            html.append(f'<span style="background-color: #ffcccc; color: #cc0000;">{text}</span>')
        elif op == "+":
            html.append(f'<span style="background-color: #ccffcc; color: #00cc00;">{text}</span>')
    
    return "".join(html)


def format_diff_unified(diffs: List[Dict[str, Any]], context_lines: int = 3) -> str:
    """
    Format diff in unified diff format.
    
    Args:
        diffs: List of diff operations
        context_lines: Number of context lines to show
        
    Returns:
        Unified diff format string
    """
    lines = []
    current_line = 1
    
    for diff in diffs:
        op = diff["operation"]
        text = diff["text"]
        text_lines = text.split("\n")
        
        for line in text_lines[:-1]:  # All but last (which may be empty)
            if op == "-":
                lines.append(f"-{line}")
            elif op == "+":
                lines.append(f"+{line}")
            elif op == "=":
                lines.append(f" {line}")
            current_line += 1
    
    return "\n".join(lines)


def calculate_diff_stats(diffs: List[Dict[str, Any]]) -> Dict[str, int]:
    """
    Calculate statistics about the diff.
    
    Args:
        diffs: List of diff operations
        
    Returns:
        Dictionary with stats: additions, deletions, unchanged
    """
    stats = {"additions": 0, "deletions": 0, "unchanged": 0}
    
    for diff in diffs:
        op = diff["operation"]
        text = diff["text"]
        length = len(text)
        
        if op == "+":
            stats["additions"] += length
        elif op == "-":
            stats["deletions"] += length
        elif op == "=":
            stats["unchanged"] += length
    
    return stats


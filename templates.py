"""Prompt templates with variable substitution."""
from typing import Dict, Optional
import re
import structlog

from database import db

logger = structlog.get_logger()


class TemplateManager:
    """Manages prompt templates."""
    
    def __init__(self):
        self.logger = logger.bind(component="templates")
    
    def create_template(
        self,
        template_id: str,
        template_text: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        variables: Optional[List[str]] = None
    ) -> int:
        """Create a new prompt template."""
        # Extract variables from template if not provided
        if variables is None:
            variables = self._extract_variables(template_text)
        
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO prompt_templates (
                    template_id, name, description, template_text, variables
                ) VALUES (?, ?, ?, ?, ?)
            """, (
                template_id,
                name,
                description,
                template_text,
                ",".join(variables) if variables else ""
            ))
            conn.commit()
            return cursor.lastrowid
    
    def get_template(self, template_id: str) -> Optional[Dict]:
        """Get a template by ID."""
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM prompt_templates
                WHERE template_id = ? AND is_active = 1
            """, (template_id,))
            
            template = cursor.fetchone()
            if template:
                return dict(template)
            return None
    
    def render_template(self, template_id: str, variables: Dict[str, str]) -> str:
        """
        Render a template with variables.
        
        Args:
            template_id: Template identifier
            variables: Dictionary of variable values
            
        Returns:
            Rendered prompt string
        """
        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Template {template_id} not found")
        
        template_text = template['template_text']
        
        # Replace variables in format {variable_name}
        rendered = template_text
        for var_name, var_value in variables.items():
            pattern = r'\{' + re.escape(var_name) + r'\}'
            rendered = re.sub(pattern, str(var_value), rendered)
        
        # Check for missing variables
        missing_vars = re.findall(r'\{(\w+)\}', rendered)
        if missing_vars:
            self.logger.warning(
                "Missing template variables",
                template_id=template_id,
                missing=missing_vars
            )
        
        return rendered
    
    def _extract_variables(self, template_text: str) -> List[str]:
        """Extract variable names from template."""
        variables = re.findall(r'\{(\w+)\}', template_text)
        return list(set(variables))  # Remove duplicates
    
    def list_templates(self) -> List[Dict]:
        """List all active templates."""
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT template_id, name, description, variables
                FROM prompt_templates
                WHERE is_active = 1
            """)
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def delete_template(self, template_id: str):
        """Deactivate a template."""
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE prompt_templates
                SET is_active = 0
                WHERE template_id = ?
            """, (template_id,))
            conn.commit()


# Global template manager
template_manager = TemplateManager()


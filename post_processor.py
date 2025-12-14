"""Response Post-Processing."""
from typing import List, Dict, Optional
import re
import structlog

logger = structlog.get_logger()


class PostProcessor:
    """Post-processes LLM responses."""
    
    def __init__(self):
        self.logger = logger.bind(component="post_processor")
    
    def process(
        self,
        response: str,
        operations: List[str]
    ) -> Dict:
        """
        Apply post-processing operations to response.
        
        Operations:
        - format_markdown: Format markdown
        - extract_entities: Extract named entities
        - add_toc: Add table of contents
        - summarize: Create summary
        - format_code: Format code blocks
        - translate: Translate (requires target_lang)
        - grammar_check: Check grammar
        """
        result = response
        metadata = {}
        
        for op in operations:
            if op == "format_markdown":
                result, meta = self._format_markdown(result)
                metadata.update(meta)
            elif op == "extract_entities":
                entities = self._extract_entities(result)
                metadata["entities"] = entities
            elif op == "add_toc":
                result = self._add_toc(result)
            elif op == "summarize":
                summary = self._summarize(result)
                metadata["summary"] = summary
            elif op == "format_code":
                result = self._format_code(result)
            elif op.startswith("translate:"):
                target_lang = op.split(":")[1]
                result = self._translate(result, target_lang)
            elif op == "grammar_check":
                result, issues = self._grammar_check(result)
                metadata["grammar_issues"] = issues
        
        return {
            "processed_response": result,
            "metadata": metadata,
            "original_length": len(response),
            "processed_length": len(result)
        }
    
    def _format_markdown(self, text: str) -> tuple[str, Dict]:
        """Format markdown text."""
        # Ensure proper markdown formatting
        formatted = text
        
        # Fix headers
        formatted = re.sub(r'^#+\s*(.+)$', r'# \1', formatted, flags=re.MULTILINE)
        
        # Ensure code blocks are properly formatted
        formatted = re.sub(r'```(\w+)?\n', r'```\1\n', formatted)
        
        return formatted, {"markdown_formatted": True}
    
    def _extract_entities(self, text: str) -> List[Dict]:
        """Extract named entities (simplified)."""
        entities = []
        
        # Extract emails
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
        for email in emails:
            entities.append({"type": "email", "value": email})
        
        # Extract URLs
        urls = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', text)
        for url in urls:
            entities.append({"type": "url", "value": url})
        
        # Extract dates (simplified)
        dates = re.findall(r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b', text)
        for date in dates:
            entities.append({"type": "date", "value": date})
        
        return entities
    
    def _add_toc(self, text: str) -> str:
        """Add table of contents to markdown."""
        headers = re.findall(r'^(#{1,6})\s+(.+)$', text, re.MULTILINE)
        
        if not headers:
            return text
        
        toc = "## Table of Contents\n\n"
        for level, title in headers:
            indent = "  " * (len(level) - 1)
            anchor = re.sub(r'[^\w\s-]', '', title.lower()).replace(' ', '-')
            toc += f"{indent}- [{title}](#{anchor})\n"
        
        toc += "\n---\n\n"
        
        return toc + text
    
    def _summarize(self, text: str, max_sentences: int = 3) -> str:
        """Create a summary (simplified - first sentences)."""
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        summary_sentences = sentences[:max_sentences]
        return '. '.join(summary_sentences) + '.'
    
    def _format_code(self, text: str) -> str:
        """Format code blocks."""
        # Ensure code blocks have proper formatting
        formatted = re.sub(r'```(\w+)?\n', r'```\1\n', text)
        return formatted
    
    def _translate(self, text: str, target_lang: str) -> str:
        """Translate text (placeholder - would use translation API)."""
        # In production, would use translation API
        self.logger.warning("Translation not implemented", target_lang=target_lang)
        return text
    
    def _grammar_check(self, text: str) -> tuple[str, List[str]]:
        """Check grammar (simplified - basic checks)."""
        issues = []
        corrected = text
        
        # Basic checks
        # Double spaces
        if '  ' in text:
            corrected = re.sub(r' +', ' ', corrected)
            issues.append("Multiple spaces found")
        
        # Missing spaces after punctuation
        corrected = re.sub(r'([.!?])([A-Za-z])', r'\1 \2', corrected)
        
        return corrected, issues


# Global post processor
post_processor = PostProcessor()


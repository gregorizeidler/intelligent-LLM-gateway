"""Response quality scoring system."""
from typing import Optional
from sentence_transformers import SentenceTransformer
import structlog

logger = structlog.get_logger()


class QualityScorer:
    """Scores response quality using multiple metrics."""
    
    def __init__(self):
        self.logger = logger.bind(component="quality_scorer")
        try:
            self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
            self.logger.info("Quality scorer initialized")
        except Exception as e:
            self.logger.error("Failed to initialize embedder", error=str(e))
            self.embedder = None
    
    def score_response(
        self,
        prompt: str,
        response: str,
        reference_response: Optional[str] = None
    ) -> dict:
        """
        Score response quality.
        
        Returns:
            {
                "overall_score": 0.0-1.0,
                "completeness": 0.0-1.0,
                "relevance": 0.0-1.0,
                "similarity": 0.0-1.0 (if reference provided),
                "length_score": 0.0-1.0
            }
        """
        scores = {
            "overall_score": 0.5,
            "completeness": 0.5,
            "relevance": 0.5,
            "similarity": None,
            "length_score": 0.5
        }
        
        # Length score (not too short, not too long)
        response_length = len(response.split())
        prompt_length = len(prompt.split())
        
        if response_length < 10:
            length_score = 0.3  # Too short
        elif response_length > prompt_length * 10:
            length_score = 0.7  # Might be too verbose
        else:
            length_score = 1.0  # Good length
        
        scores["length_score"] = length_score
        
        # Completeness (check for common incomplete patterns)
        incomplete_patterns = [
            "...",
            "[incomplete",
            "sorry, i cannot",
            "i'm not able to",
            "i don't have enough information"
        ]
        
        response_lower = response.lower()
        is_incomplete = any(pattern in response_lower for pattern in incomplete_patterns)
        completeness = 0.3 if is_incomplete else 0.9
        scores["completeness"] = completeness
        
        # Relevance (semantic similarity to prompt)
        if self.embedder:
            try:
                prompt_embedding = self.embedder.encode(prompt)
                response_embedding = self.embedder.encode(response)
                
                # Cosine similarity
                import numpy as np
                similarity = np.dot(prompt_embedding, response_embedding) / (
                    np.linalg.norm(prompt_embedding) * np.linalg.norm(response_embedding)
                )
                
                # Normalize to 0-1
                relevance = (similarity + 1) / 2
                scores["relevance"] = float(relevance)
            except Exception as e:
                self.logger.warning("Failed to calculate relevance", error=str(e))
        
        # Similarity to reference (if provided)
        if reference_response and self.embedder:
            try:
                response_embedding = self.embedder.encode(response)
                reference_embedding = self.embedder.encode(reference_response)
                
                import numpy as np
                similarity = np.dot(response_embedding, reference_embedding) / (
                    np.linalg.norm(response_embedding) * np.linalg.norm(reference_embedding)
                )
                
                similarity_score = (similarity + 1) / 2
                scores["similarity"] = float(similarity_score)
            except Exception as e:
                self.logger.warning("Failed to calculate similarity", error=str(e))
        
        # Overall score (weighted average)
        weights = {
            "completeness": 0.3,
            "relevance": 0.4,
            "length_score": 0.2,
            "similarity": 0.1 if scores["similarity"] else 0.0
        }
        
        # Adjust weights if similarity not available
        if scores["similarity"] is None:
            weights["relevance"] = 0.5
            weights["length_score"] = 0.2
        
        overall = (
            scores["completeness"] * weights["completeness"] +
            scores["relevance"] * weights["relevance"] +
            scores["length_score"] * weights["length_score"] +
            (scores["similarity"] or 0) * weights.get("similarity", 0)
        )
        
        scores["overall_score"] = float(overall)
        
        return scores
    
    def should_retry(self, quality_score: float, threshold: float = 0.6) -> bool:
        """Determine if response should be retried with better model."""
        return quality_score < threshold


# Global quality scorer
quality_scorer = QualityScorer()


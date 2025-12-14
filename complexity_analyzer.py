"""Complexity Analyzer for intelligent routing."""
import time
import re
from typing import Dict, List
from transformers import pipeline
import structlog

from models import ComplexityLevel, ComplexityAnalysis

logger = structlog.get_logger()


class ComplexityAnalyzer:
    """Analyzes prompt complexity using heuristics and zero-shot classification."""
    
    def __init__(self, model_name: str = "facebook/bart-large-mnli"):
        """
        Initialize the complexity analyzer.
        
        Args:
            model_name: HuggingFace model for zero-shot classification.
                       Use 'distilbart-mnli-12-3' for faster inference.
        """
        self.logger = logger.bind(component="complexity_analyzer")
        self.logger.info("Initializing complexity analyzer", model=model_name)
        
        try:
            self.classifier = pipeline(
                "zero-shot-classification",
                model=model_name,
                device=-1  # CPU
            )
            self.logger.info("Complexity analyzer initialized successfully")
        except Exception as e:
            self.logger.error("Failed to initialize classifier", error=str(e))
            self.classifier = None
        
        # Heuristic patterns for fast pre-filtering
        self.complex_patterns = {
            "coding": [
                r"\b(function|def|class|import|async|await|bug|error|exception|test|unit|integration)\b",
                r"\b(code|programming|algorithm|data structure|recursion|optimization)\b",
                r"```[\s\S]*?```",  # Code blocks
            ],
            "math": [
                r"\b(equation|differential|integral|calculus|theorem|proof|matrix|vector)\b",
                r"\b(solve|calculate|compute|derive|prove|mathematical)\b",
                r"[∫∑∏√∞±×÷]",  # Math symbols
            ],
            "legal": [
                r"\b(legal|law|contract|jurisdiction|statute|regulation|compliance)\b",
                r"\b(analyze|interpret|precedent|case law)\b",
            ],
            "reasoning": [
                r"\b(analyze|reason|logic|deduce|infer|conclude|evaluate|critique)\b",
                r"\b(why|how|explain|compare|contrast|pros and cons)\b",
            ],
        }
        
        # Classification labels
        self.labels = [
            "simple conversation",
            "factual question",
            "creative writing",
            "coding task",
            "complex reasoning",
            "mathematical problem",
            "legal analysis",
            "scientific explanation",
        ]
        
        # Complexity mapping
        self.complexity_map = {
            "simple conversation": ComplexityLevel.SIMPLE,
            "factual question": ComplexityLevel.SIMPLE,
            "creative writing": ComplexityLevel.MEDIUM,
            "coding task": ComplexityLevel.COMPLEX,
            "complex reasoning": ComplexityLevel.COMPLEX,
            "mathematical problem": ComplexityLevel.COMPLEX,
            "legal analysis": ComplexityLevel.COMPLEX,
            "scientific explanation": ComplexityLevel.MEDIUM,
        }
    
    def _apply_heuristics(self, prompt: str) -> Dict[str, float]:
        """Apply fast heuristic checks before ML classification."""
        prompt_lower = prompt.lower()
        heuristic_scores = {}
        
        for category, patterns in self.complex_patterns.items():
            matches = sum(1 for pattern in patterns if re.search(pattern, prompt_lower, re.IGNORECASE))
            heuristic_scores[category] = min(matches / len(patterns), 1.0)
        
        return heuristic_scores
    
    def _calculate_complexity_score(self, label: str, confidence: float, heuristic_scores: Dict[str, float]) -> float:
        """Calculate final complexity score from label, confidence, and heuristics."""
        base_score = {
            ComplexityLevel.SIMPLE: 0.2,
            ComplexityLevel.MEDIUM: 0.5,
            ComplexityLevel.COMPLEX: 0.8,
        }.get(self.complexity_map.get(label, ComplexityLevel.MEDIUM), 0.5)
        
        # Boost score if heuristics indicate complexity
        max_heuristic = max(heuristic_scores.values()) if heuristic_scores else 0.0
        heuristic_boost = max_heuristic * 0.3
        
        # Weighted combination
        final_score = base_score * confidence + heuristic_boost
        
        return min(max(final_score, 0.0), 1.0)
    
    def score_prompt(self, prompt: str) -> ComplexityAnalysis:
        """
        Analyze prompt complexity and return routing decision.
        
        Args:
            prompt: User's prompt text
            
        Returns:
            ComplexityAnalysis with level, score, and metadata
        """
        start_time = time.time()
        
        # Layer 1: Heuristics (ultra-fast)
        heuristic_scores = self._apply_heuristics(prompt)
        
        # Layer 2: Zero-shot classification (fast)
        if self.classifier is None:
            # Fallback to heuristic-only if classifier unavailable
            self.logger.warning("Classifier unavailable, using heuristics only")
            max_category = max(heuristic_scores.items(), key=lambda x: x[1]) if heuristic_scores else ("", 0.0)
            
            if max_category[1] > 0.5:
                level = ComplexityLevel.COMPLEX
                reason = f"Heuristic: {max_category[0]}"
                score = 0.8
                confidence = max_category[1]
            else:
                level = ComplexityLevel.SIMPLE
                reason = "Simple query"
                score = 0.2
                confidence = 0.7
        else:
            try:
                result = self.classifier(prompt, self.labels)
                
                top_label = result['labels'][0]
                top_score = result['scores'][0]
                
                # Calculate final complexity score
                score = self._calculate_complexity_score(top_label, top_score, heuristic_scores)
                
                # Determine level
                if score < 0.3:
                    level = ComplexityLevel.SIMPLE
                elif score < 0.7:
                    level = ComplexityLevel.MEDIUM
                else:
                    level = ComplexityLevel.COMPLEX
                
                reason = top_label
                confidence = top_score
                label_probs = dict(zip(result['labels'], result['scores']))
                
            except Exception as e:
                self.logger.error("Classification failed", error=str(e))
                # Fallback
                level = ComplexityLevel.MEDIUM
                reason = "Classification error"
                score = 0.5
                confidence = 0.5
                label_probs = {}
        
        latency_ms = (time.time() - start_time) * 1000
        
        analysis = ComplexityAnalysis(
            level=level,
            score=score,
            reason=reason,
            confidence=confidence,
            latency_ms=latency_ms,
            labels=label_probs if 'label_probs' in locals() else {}
        )
        
        self.logger.debug(
            "Complexity analysis complete",
            level=level.value,
            score=score,
            latency_ms=latency_ms
        )
        
        return analysis


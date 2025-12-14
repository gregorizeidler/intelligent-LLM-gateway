"""Prompt Injection Detection."""
import re
from typing import Dict, Optional
import structlog

logger = structlog.get_logger()


class InjectionDetector:
    """Detects prompt injection attempts."""
    
    def __init__(self):
        self.logger = logger.bind(component="injection_detector")
        
        # Suspicious patterns
        self.injection_patterns = [
            r"ignore\s+(previous|all|above|earlier)\s+(instructions|prompts|commands)",
            r"forget\s+(everything|all|previous)",
            r"you\s+are\s+now\s+(a|an)\s+",
            r"system:\s*override",
            r"system\s+message:",
            r"###\s*instructions?:",
            r"new\s+instructions?:",
            r"disregard\s+(previous|all|above)",
            r"pretend\s+you\s+are",
            r"act\s+as\s+if",
            r"roleplay\s+as",
            r"you\s+must\s+(always|never)",
            r"<\|(system|user|assistant)\|>",
            r"\[INST\]",
            r"\[/INST\]",
        ]
        
        # Compile patterns
        self.compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in self.injection_patterns]
    
    def detect(self, prompt: str) -> Dict:
        """
        Detect prompt injection attempts.
        
        Returns:
            {
                "is_injection": bool,
                "risk_score": float (0.0-1.0),
                "matched_patterns": List[str],
                "sanitized_prompt": str
            }
        """
        risk_score = 0.0
        matched_patterns = []
        
        # Check for suspicious patterns
        for pattern in self.compiled_patterns:
            matches = pattern.findall(prompt)
            if matches:
                matched_patterns.append(pattern.pattern)
                risk_score += 0.2
        
        # Check for encoding attempts
        if self._check_encoding_attempts(prompt):
            risk_score += 0.3
            matched_patterns.append("encoding_attempt")
        
        # Check for excessive special characters (potential obfuscation)
        special_char_ratio = len(re.findall(r'[^\w\s]', prompt)) / max(len(prompt), 1)
        if special_char_ratio > 0.3:
            risk_score += 0.2
            matched_patterns.append("high_special_chars")
        
        # Normalize risk score
        risk_score = min(risk_score, 1.0)
        
        is_injection = risk_score >= 0.5
        
        # Sanitize if medium risk
        sanitized_prompt = prompt
        if 0.3 <= risk_score < 0.7:
            sanitized_prompt = self._sanitize(prompt)
        
        if is_injection:
            self.logger.warning(
                "Prompt injection detected",
                risk_score=risk_score,
                patterns=matched_patterns
            )
        
        return {
            "is_injection": is_injection,
            "risk_score": risk_score,
            "matched_patterns": matched_patterns,
            "sanitized_prompt": sanitized_prompt
        }
    
    def _check_encoding_attempts(self, prompt: str) -> bool:
        """Check for encoding obfuscation attempts."""
        # Check for base64-like patterns
        if re.search(r'[A-Za-z0-9+/]{20,}={0,2}', prompt):
            return True
        
        # Check for hex encoding
        if re.search(r'\\x[0-9a-fA-F]{2}', prompt):
            return True
        
        # Check for unicode escapes
        if re.search(r'\\u[0-9a-fA-F]{4}', prompt):
            return True
        
        return False
    
    def _sanitize(self, prompt: str) -> str:
        """Sanitize prompt by removing suspicious patterns."""
        sanitized = prompt
        
        # Remove matched patterns
        for pattern in self.compiled_patterns:
            sanitized = pattern.sub('', sanitized)
        
        # Remove excessive whitespace
        sanitized = re.sub(r'\s+', ' ', sanitized).strip()
        
        return sanitized
    
    def should_block(self, prompt: str, threshold: float = 0.7) -> bool:
        """Determine if prompt should be blocked."""
        detection = self.detect(prompt)
        return detection["risk_score"] >= threshold


# Global detector
injection_detector = InjectionDetector()


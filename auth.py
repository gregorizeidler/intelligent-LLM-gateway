"""Authentication and API key management."""
import hashlib
import secrets
from typing import Optional
from datetime import datetime, timedelta
import structlog

from database import db

logger = structlog.get_logger()


class APIKeyManager:
    """Manages API keys and authentication."""
    
    def __init__(self):
        self.logger = logger.bind(component="auth")
    
    def generate_api_key(self, user_id: Optional[str] = None) -> str:
        """Generate a new API key."""
        api_key = f"sk-{secrets.token_urlsafe(32)}"
        key_hash = self._hash_key(api_key)
        
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO api_keys (key_hash, user_id)
                VALUES (?, ?)
            """, (key_hash, user_id))
            conn.commit()
        
        self.logger.info("API key generated", user_id=user_id)
        return api_key
    
    def _hash_key(self, api_key: str) -> str:
        """Hash API key for storage."""
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    def validate_api_key(self, api_key: str) -> Optional[dict]:
        """Validate API key and return user info."""
        key_hash = self._hash_key(api_key)
        
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM api_keys
                WHERE key_hash = ? AND is_active = 1
            """, (key_hash,))
            
            result = cursor.fetchone()
            
            if result:
                # Update last_used
                cursor.execute("""
                    UPDATE api_keys
                    SET last_used = CURRENT_TIMESTAMP
                    WHERE key_hash = ?
                """, (key_hash,))
                conn.commit()
                
                return dict(result)
        
        return None
    
    def check_rate_limit(self, api_key: str, window_minutes: int = 1) -> tuple[bool, int]:
        """
        Check if API key is within rate limit.
        Returns (is_allowed, remaining_requests)
        """
        key_hash = self._hash_key(api_key)
        
        with db._get_connection() as conn:
            cursor = conn.cursor()
            
            # Get API key limits
            cursor.execute("""
                SELECT rate_limit_per_minute FROM api_keys
                WHERE key_hash = ?
            """, (key_hash,))
            
            key_info = cursor.fetchone()
            if not key_info:
                return False, 0
            
            limit = key_info['rate_limit_per_minute']
            
            # Get current window start
            window_start = datetime.now().replace(second=0, microsecond=0)
            
            # Get or create rate limit record
            cursor.execute("""
                SELECT * FROM rate_limits
                WHERE api_key_hash = ? AND window_start = ?
            """, (key_hash, window_start))
            
            record = cursor.fetchone()
            
            if record:
                count = record['request_count']
                if count >= limit:
                    return False, 0
                
                # Increment count
                cursor.execute("""
                    UPDATE rate_limits
                    SET request_count = request_count + 1
                    WHERE api_key_hash = ? AND window_start = ?
                """, (key_hash, window_start))
                conn.commit()
                
                return True, limit - count - 1
            else:
                # Create new record
                cursor.execute("""
                    INSERT INTO rate_limits (api_key_hash, window_start, request_count)
                    VALUES (?, ?, 1)
                """, (key_hash, window_start))
                conn.commit()
                
                return True, limit - 1
    
    def revoke_api_key(self, api_key: str):
        """Revoke an API key."""
        key_hash = self._hash_key(api_key)
        
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE api_keys
                SET is_active = 0
                WHERE key_hash = ?
            """, (key_hash,))
            conn.commit()
        
        self.logger.info("API key revoked", key_hash=key_hash[:8])


# Global API key manager
api_key_manager = APIKeyManager()


"""Semantic Caching for LLM Gateway."""
import hashlib
import json
from typing import Optional, Tuple
import redis
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer
import structlog

from models import LLMResponse
from config import settings

logger = structlog.get_logger()


class SemanticCache:
    """Semantic cache using Redis + Qdrant for similarity search."""
    
    def __init__(self):
        self.logger = logger.bind(component="semantic_cache")
        self.cache_enabled = settings.cache_enabled
        
        if not self.cache_enabled:
            self.logger.info("Semantic cache disabled")
            return
        
        # Initialize Redis for metadata storage
        try:
            self.redis_client = redis.Redis(
                host=settings.redis_host,
                port=settings.redis_port,
                db=settings.redis_db,
                decode_responses=True
            )
            self.redis_client.ping()
            self.logger.info("Redis connected")
        except Exception as e:
            self.logger.error("Redis connection failed", error=str(e))
            self.redis_client = None
            self.cache_enabled = False
        
        # Initialize Qdrant for vector search
        try:
            self.qdrant_client = QdrantClient(
                host=settings.qdrant_host,
                port=settings.qdrant_port
            )
            self.collection_name = "llm_cache"
            self._ensure_collection()
            self.logger.info("Qdrant connected")
        except Exception as e:
            self.logger.error("Qdrant connection failed", error=str(e))
            self.qdrant_client = None
            self.cache_enabled = False
        
        # Initialize embedding model
        try:
            self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
            self.embedding_dim = 384
            self.logger.info("Embedding model loaded")
        except Exception as e:
            self.logger.error("Failed to load embedding model", error=str(e))
            self.embedder = None
            self.cache_enabled = False
    
    def _ensure_collection(self):
        """Ensure Qdrant collection exists."""
        if not self.qdrant_client:
            return
        
        try:
            collections = self.qdrant_client.get_collections().collections
            collection_names = [c.name for c in collections]
            
            if self.collection_name not in collection_names:
                self.qdrant_client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.embedding_dim,
                        distance=Distance.COSINE
                    )
                )
                self.logger.info("Created Qdrant collection", collection=self.collection_name)
        except Exception as e:
            self.logger.error("Failed to ensure collection", error=str(e))
    
    def _generate_key(self, prompt: str) -> str:
        """Generate a cache key from prompt."""
        return hashlib.md5(prompt.encode()).hexdigest()
    
    def _generate_embedding(self, text: str) -> list:
        """Generate embedding for text."""
        if not self.embedder:
            return None
        return self.embedder.encode(text).tolist()
    
    def get(self, prompt: str, similarity_threshold: float = 0.85) -> Optional[LLMResponse]:
        """
        Get cached response if similar prompt exists.
        
        Args:
            prompt: User prompt
            similarity_threshold: Minimum similarity score (0-1)
            
        Returns:
            Cached LLMResponse if found, None otherwise
        """
        if not self.cache_enabled:
            return None
        
        try:
            # First, try exact match
            exact_key = self._generate_key(prompt)
            cached_data = self.redis_client.get(f"cache:{exact_key}")
            if cached_data:
                self.logger.debug("Exact cache hit", key=exact_key)
                return self._deserialize_response(cached_data)
            
            # Then, try semantic similarity search
            if self.qdrant_client and self.embedder:
                embedding = self._generate_embedding(prompt)
                if embedding:
                    search_results = self.qdrant_client.search(
                        collection_name=self.collection_name,
                        query_vector=embedding,
                        limit=1,
                        score_threshold=similarity_threshold
                    )
                    
                    if search_results:
                        best_match = search_results[0]
                        if best_match.score >= similarity_threshold:
                            # Get the cached response from Redis
                            cache_key = best_match.payload.get("cache_key")
                            if cache_key:
                                cached_data = self.redis_client.get(f"cache:{cache_key}")
                                if cached_data:
                                    self.logger.debug(
                                        "Semantic cache hit",
                                        score=best_match.score,
                                        key=cache_key
                                    )
                                    response = self._deserialize_response(cached_data)
                                    response.cached = True
                                    return response
            
            return None
        except Exception as e:
            self.logger.error("Cache lookup failed", error=str(e))
            return None
    
    def _determine_ttl(self, prompt: str) -> int:
        """Determine TTL based on query type."""
        prompt_lower = prompt.lower()
        
        # Factual queries - long TTL (24 hours)
        factual_keywords = ["what is", "who is", "when did", "where is", "define", "explain"]
        if any(keyword in prompt_lower for keyword in factual_keywords):
            return 86400  # 24 hours
        
        # Creative queries - short TTL (1 hour)
        creative_keywords = ["write", "create", "imagine", "story", "poem", "creative"]
        if any(keyword in prompt_lower for keyword in creative_keywords):
            return 3600  # 1 hour
        
        # Time-sensitive - no cache
        time_sensitive = ["current", "today", "now", "latest", "recent", "news", "stock", "price"]
        if any(keyword in prompt_lower for keyword in time_sensitive):
            return 0  # No cache
        
        # Code queries - medium TTL (6 hours)
        code_keywords = ["code", "function", "class", "algorithm", "programming"]
        if any(keyword in prompt_lower for keyword in code_keywords):
            return 21600  # 6 hours
        
        # Math problems - medium-long TTL (12 hours)
        math_keywords = ["solve", "calculate", "equation", "math", "compute"]
        if any(keyword in prompt_lower for keyword in math_keywords):
            return 43200  # 12 hours
        
        # Default TTL
        return settings.cache_ttl_seconds
    
    def set(self, prompt: str, response: LLMResponse, ttl: Optional[int] = None):
        """
        Cache a response with adaptive TTL.
        
        Args:
            prompt: User prompt
            response: LLM response to cache
            ttl: Time to live in seconds (if None, uses adaptive TTL)
        """
        if not self.cache_enabled:
            return
        
        try:
            cache_key = self._generate_key(prompt)
            ttl = ttl if ttl is not None else self._determine_ttl(prompt)
            
            # Skip caching if TTL is 0
            if ttl == 0:
                return
            
            # Store in Redis
            if self.redis_client:
                serialized = self._serialize_response(response)
                self.redis_client.setex(
                    f"cache:{cache_key}",
                    ttl,
                    serialized
                )
            
            # Store embedding in Qdrant
            if self.qdrant_client and self.embedder:
                embedding = self._generate_embedding(prompt)
                if embedding:
                    point = PointStruct(
                        id=hash(cache_key) % (2**63),  # Convert to int64
                        vector=embedding,
                        payload={
                            "cache_key": cache_key,
                            "prompt": prompt[:500],  # Truncate for storage
                            "model": response.model,
                            "provider": response.provider.value,
                        }
                    )
                    self.qdrant_client.upsert(
                        collection_name=self.collection_name,
                        points=[point]
                    )
            
            self.logger.debug("Response cached", key=cache_key)
        except Exception as e:
            self.logger.error("Cache storage failed", error=str(e))
    
    def _serialize_response(self, response: LLMResponse) -> str:
        """Serialize LLMResponse to JSON string."""
        return json.dumps({
            "content": response.content,
            "model": response.model,
            "provider": response.provider.value,
            "tokens_used": response.tokens_used,
            "latency_ms": response.latency_ms,
            "cost": response.cost,
        })
    
    def _deserialize_response(self, data: str) -> LLMResponse:
        """Deserialize JSON string to LLMResponse."""
        obj = json.loads(data)
        return LLMResponse(
            content=obj["content"],
            model=obj["model"],
            provider=obj["provider"],
            tokens_used=obj.get("tokens_used"),
            latency_ms=obj["latency_ms"],
            cost=obj.get("cost"),
            cached=True
        )
    
    def clear(self):
        """Clear all cached entries."""
        if not self.cache_enabled:
            return
        
        try:
            if self.redis_client:
                keys = self.redis_client.keys("cache:*")
                if keys:
                    self.redis_client.delete(*keys)
            
            if self.qdrant_client:
                self.qdrant_client.delete_collection(self.collection_name)
                self._ensure_collection()
            
            self.logger.info("Cache cleared")
        except Exception as e:
            self.logger.error("Cache clear failed", error=str(e))


# Global cache instance
semantic_cache = SemanticCache()


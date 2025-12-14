"""Tenant Policy Manager for Multi-Tenancy Support."""
from typing import Dict, Optional, List, Any
from dataclasses import dataclass
from enum import Enum
import json
import structlog
from database import db

logger = structlog.get_logger()


class TenantTier(str, Enum):
    """Tenant subscription tiers."""
    FREE = "free"
    BASIC = "basic"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class RateLimitPolicy:
    """Rate limiting policy for a tenant."""
    
    def __init__(
        self,
        requests_per_minute: int = 60,
        requests_per_hour: int = 1000,
        requests_per_day: int = 10000,
        tokens_per_minute: int = 100000,
        tokens_per_hour: int = 1000000
    ):
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        self.requests_per_day = requests_per_day
        self.tokens_per_minute = tokens_per_minute
        self.tokens_per_hour = tokens_per_hour


class ModelAccessPolicy:
    """Model access policy for a tenant."""
    
    def __init__(
        self,
        allowed_providers: List[str],
        allowed_models: List[str],
        max_complexity_level: str = "complex",
        allow_ensemble: bool = False,
        allow_workflows: bool = False
    ):
        self.allowed_providers = allowed_providers
        self.allowed_models = allowed_models
        self.max_complexity_level = max_complexity_level
        self.allow_ensemble = allow_ensemble
        self.allow_workflows = allow_workflows


class CostPolicy:
    """Cost management policy for a tenant."""
    
    def __init__(
        self,
        monthly_budget: float,
        alert_threshold: float = 0.8,
        auto_downgrade: bool = False,
        max_cost_per_request: Optional[float] = None
    ):
        self.monthly_budget = monthly_budget
        self.alert_threshold = alert_threshold
        self.auto_downgrade = auto_downgrade
        self.max_cost_per_request = max_cost_per_request


@dataclass
class TenantPolicy:
    """Complete tenant policy."""
    tenant_id: str
    tier: TenantTier
    rate_limit: RateLimitPolicy
    model_access: ModelAccessPolicy
    cost_policy: CostPolicy
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert policy to dictionary."""
        return {
            "tenant_id": self.tenant_id,
            "tier": self.tier.value,
            "rate_limit": {
                "requests_per_minute": self.rate_limit.requests_per_minute,
                "requests_per_hour": self.rate_limit.requests_per_hour,
                "requests_per_day": self.rate_limit.requests_per_day,
                "tokens_per_minute": self.rate_limit.tokens_per_minute,
                "tokens_per_hour": self.rate_limit.tokens_per_hour,
            },
            "model_access": {
                "allowed_providers": self.model_access.allowed_providers,
                "allowed_models": self.model_access.allowed_models,
                "max_complexity_level": self.model_access.max_complexity_level,
                "allow_ensemble": self.model_access.allow_ensemble,
                "allow_workflows": self.model_access.allow_workflows,
            },
            "cost_policy": {
                "monthly_budget": self.cost_policy.monthly_budget,
                "alert_threshold": self.cost_policy.alert_threshold,
                "auto_downgrade": self.cost_policy.auto_downgrade,
                "max_cost_per_request": self.cost_policy.max_cost_per_request,
            },
            "metadata": self.metadata
        }


class TenantPolicyManager:
    """Manages tenant policies and multi-tenancy."""
    
    def __init__(self):
        self.logger = logger.bind(component="tenant_manager")
        self._initialize_default_policies()
    
    def _initialize_default_policies(self):
        """Initialize default policies for each tier."""
        self.default_policies = {
            TenantTier.FREE: TenantPolicy(
                tenant_id="default_free",
                tier=TenantTier.FREE,
                rate_limit=RateLimitPolicy(
                    requests_per_minute=10,
                    requests_per_hour=100,
                    requests_per_day=1000,
                    tokens_per_minute=10000,
                    tokens_per_hour=100000
                ),
                model_access=ModelAccessPolicy(
                    allowed_providers=["openai", "anthropic"],
                    allowed_models=["gpt-4o-mini", "claude-3-haiku"],
                    max_complexity_level="medium",
                    allow_ensemble=False,
                    allow_workflows=False
                ),
                cost_policy=CostPolicy(
                    monthly_budget=10.0,
                    alert_threshold=0.8,
                    auto_downgrade=True,
                    max_cost_per_request=0.01
                ),
                metadata={"description": "Free tier with limited access"}
            ),
            TenantTier.BASIC: TenantPolicy(
                tenant_id="default_basic",
                tier=TenantTier.BASIC,
                rate_limit=RateLimitPolicy(
                    requests_per_minute=60,
                    requests_per_hour=1000,
                    requests_per_day=10000,
                    tokens_per_minute=100000,
                    tokens_per_hour=1000000
                ),
                model_access=ModelAccessPolicy(
                    allowed_providers=["openai", "anthropic", "google"],
                    allowed_models=["gpt-4o-mini", "gpt-3.5-turbo", "claude-3-haiku", "gemini-pro"],
                    max_complexity_level="complex",
                    allow_ensemble=False,
                    allow_workflows=True
                ),
                cost_policy=CostPolicy(
                    monthly_budget=100.0,
                    alert_threshold=0.8,
                    auto_downgrade=False,
                    max_cost_per_request=0.1
                ),
                metadata={"description": "Basic tier with standard access"}
            ),
            TenantTier.PRO: TenantPolicy(
                tenant_id="default_pro",
                tier=TenantTier.PRO,
                rate_limit=RateLimitPolicy(
                    requests_per_minute=300,
                    requests_per_hour=10000,
                    requests_per_day=100000,
                    tokens_per_minute=500000,
                    tokens_per_hour=5000000
                ),
                model_access=ModelAccessPolicy(
                    allowed_providers=["openai", "anthropic", "google", "cohere", "groq"],
                    allowed_models=["*"],  # All models
                    max_complexity_level="complex",
                    allow_ensemble=True,
                    allow_workflows=True
                ),
                cost_policy=CostPolicy(
                    monthly_budget=1000.0,
                    alert_threshold=0.8,
                    auto_downgrade=False,
                    max_cost_per_request=None
                ),
                metadata={"description": "Pro tier with full access"}
            ),
            TenantTier.ENTERPRISE: TenantPolicy(
                tenant_id="default_enterprise",
                tier=TenantTier.ENTERPRISE,
                rate_limit=RateLimitPolicy(
                    requests_per_minute=1000,
                    requests_per_hour=100000,
                    requests_per_day=1000000,
                    tokens_per_minute=10000000,
                    tokens_per_hour=100000000
                ),
                model_access=ModelAccessPolicy(
                    allowed_providers=["*"],  # All providers
                    allowed_models=["*"],  # All models
                    max_complexity_level="complex",
                    allow_ensemble=True,
                    allow_workflows=True
                ),
                cost_policy=CostPolicy(
                    monthly_budget=10000.0,
                    alert_threshold=0.9,
                    auto_downgrade=False,
                    max_cost_per_request=None
                ),
                metadata={"description": "Enterprise tier with unlimited access"}
            ),
        }
    
    def create_tenant(
        self,
        tenant_id: str,
        tier: TenantTier,
        custom_policy: Optional[Dict[str, Any]] = None
    ) -> TenantPolicy:
        """Create a new tenant with policy."""
        # Start with default policy for tier
        default_policy = self.default_policies[tier]
        
        # Create custom policy if provided
        if custom_policy:
            policy = TenantPolicy(
                tenant_id=tenant_id,
                tier=tier,
                rate_limit=RateLimitPolicy(**custom_policy.get("rate_limit", {})),
                model_access=ModelAccessPolicy(**custom_policy.get("model_access", {})),
                cost_policy=CostPolicy(**custom_policy.get("cost_policy", {})),
                metadata=custom_policy.get("metadata", {})
            )
        else:
            policy = TenantPolicy(
                tenant_id=tenant_id,
                tier=tier,
                rate_limit=default_policy.rate_limit,
                model_access=default_policy.model_access,
                cost_policy=default_policy.cost_policy,
                metadata=default_policy.metadata
            )
        
        # Store in database
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tenant_policies (
                    tenant_id TEXT PRIMARY KEY,
                    policy_data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                INSERT OR REPLACE INTO tenant_policies (tenant_id, policy_data)
                VALUES (?, ?)
            """, (tenant_id, json.dumps(policy.to_dict())))
            
            conn.commit()
        
        self.logger.info("Tenant created", tenant_id=tenant_id, tier=tier.value)
        return policy
    
    def get_tenant_policy(self, tenant_id: str) -> Optional[TenantPolicy]:
        """Get tenant policy."""
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT policy_data FROM tenant_policies WHERE tenant_id = ?
            """, (tenant_id,))
            
            row = cursor.fetchone()
            if row:
                policy_dict = json.loads(row["policy_data"])
                return self._dict_to_policy(policy_dict)
        
        # Return default free tier if not found
        self.logger.warning("Tenant not found, using default", tenant_id=tenant_id)
        return self.default_policies[TenantTier.FREE]
    
    def update_tenant_policy(
        self,
        tenant_id: str,
        updates: Dict[str, Any]
    ) -> Optional[TenantPolicy]:
        """Update tenant policy."""
        current_policy = self.get_tenant_policy(tenant_id)
        if not current_policy:
            return None
        
        # Update policy fields
        if "rate_limit" in updates:
            current_policy.rate_limit = RateLimitPolicy(**updates["rate_limit"])
        if "model_access" in updates:
            current_policy.model_access = ModelAccessPolicy(**updates["model_access"])
        if "cost_policy" in updates:
            current_policy.cost_policy = CostPolicy(**updates["cost_policy"])
        if "metadata" in updates:
            current_policy.metadata.update(updates["metadata"])
        
        # Store updated policy
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE tenant_policies
                SET policy_data = ?, updated_at = CURRENT_TIMESTAMP
                WHERE tenant_id = ?
            """, (json.dumps(current_policy.to_dict()), tenant_id))
            conn.commit()
        
        self.logger.info("Tenant policy updated", tenant_id=tenant_id)
        return current_policy
    
    def check_rate_limit(self, tenant_id: str, request_count: int = 1) -> bool:
        """Check if tenant can make request based on rate limits."""
        policy = self.get_tenant_policy(tenant_id)
        if not policy:
            return False
        
        # TODO: Implement actual rate limiting with time windows
        # For now, just return True
        return True
    
    def check_model_access(
        self,
        tenant_id: str,
        provider: str,
        model: str
    ) -> bool:
        """Check if tenant can access model."""
        policy = self.get_tenant_policy(tenant_id)
        if not policy:
            return False
        
        # Check provider access
        if "*" not in policy.model_access.allowed_providers:
            if provider not in policy.model_access.allowed_providers:
                return False
        
        # Check model access
        if "*" not in policy.model_access.allowed_models:
            if model not in policy.model_access.allowed_models:
                return False
        
        return True
    
    def check_feature_access(
        self,
        tenant_id: str,
        feature: str
    ) -> bool:
        """Check if tenant can use feature."""
        policy = self.get_tenant_policy(tenant_id)
        if not policy:
            return False
        
        if feature == "ensemble":
            return policy.model_access.allow_ensemble
        elif feature == "workflows":
            return policy.model_access.allow_workflows
        
        return False
    
    def _dict_to_policy(self, policy_dict: Dict[str, Any]) -> TenantPolicy:
        """Convert dictionary to TenantPolicy."""
        return TenantPolicy(
            tenant_id=policy_dict["tenant_id"],
            tier=TenantTier(policy_dict["tier"]),
            rate_limit=RateLimitPolicy(**policy_dict["rate_limit"]),
            model_access=ModelAccessPolicy(**policy_dict["model_access"]),
            cost_policy=CostPolicy(**policy_dict["cost_policy"]),
            metadata=policy_dict.get("metadata", {})
        )


# Global instance
tenant_manager = TenantPolicyManager()


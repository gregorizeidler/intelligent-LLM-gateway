"""Cost optimization engine with budgets and alerts."""
from typing import Optional, Dict, List
from datetime import datetime, timedelta
import structlog

from database import db
from config import settings

logger = structlog.get_logger()


class CostOptimizer:
    """Cost optimization and budget management."""
    
    def __init__(self):
        self.logger = logger.bind(component="cost_optimizer")
    
    def check_budget(self, user_id: Optional[str], cost: float) -> Dict[str, Any]:
        """
        Check if cost would exceed budget.
        
        Returns:
            {
                "within_budget": bool,
                "current_spend": float,
                "budget_amount": float,
                "remaining": float,
                "alert": bool
            }
        """
        if not user_id:
            return {
                "within_budget": True,
                "current_spend": 0.0,
                "budget_amount": None,
                "remaining": None,
                "alert": False
            }
        
        with db._get_connection() as conn:
            cursor = conn.cursor()
            
            # Get active budget
            cursor.execute("""
                SELECT * FROM budgets
                WHERE user_id = ? AND is_active = 1
                ORDER BY created_at DESC
                LIMIT 1
            """, (user_id,))
            
            budget = cursor.fetchone()
            
            if not budget:
                return {
                    "within_budget": True,
                    "current_spend": 0.0,
                    "budget_amount": None,
                    "remaining": None,
                    "alert": False
                }
            
            budget_dict = dict(budget)
            current_spend = budget_dict['current_spend'] or 0.0
            budget_amount = budget_dict['budget_amount']
            new_spend = current_spend + cost
            
            within_budget = new_spend <= budget_amount
            alert_threshold = budget_amount * budget_dict.get('alert_threshold', 0.8)
            alert = current_spend >= alert_threshold
            
            return {
                "within_budget": within_budget,
                "current_spend": current_spend,
                "budget_amount": budget_amount,
                "remaining": budget_amount - current_spend,
                "alert": alert,
                "period": budget_dict.get('period', 'monthly')
            }
    
    def record_spend(self, user_id: Optional[str], cost: float):
        """Record spending for a user."""
        if not user_id:
            return
        
        with db._get_connection() as conn:
            cursor = conn.cursor()
            
            # Update active budgets
            cursor.execute("""
                UPDATE budgets
                SET current_spend = current_spend + ?
                WHERE user_id = ? AND is_active = 1
            """, (cost, user_id))
            
            conn.commit()
    
    def create_budget(
        self,
        user_id: str,
        budget_amount: float,
        period: str = "monthly",
        alert_threshold: float = 0.8
    ) -> int:
        """Create a new budget."""
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO budgets (
                    user_id, budget_amount, period, alert_threshold
                ) VALUES (?, ?, ?, ?)
            """, (user_id, budget_amount, period, alert_threshold))
            conn.commit()
            return cursor.lastrowid
    
    def get_budget_status(self, user_id: str) -> Optional[Dict]:
        """Get current budget status."""
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM budgets
                WHERE user_id = ? AND is_active = 1
                ORDER BY created_at DESC
                LIMIT 1
            """, (user_id,))
            
            budget = cursor.fetchone()
            if budget:
                return dict(budget)
            return None
    
    def should_downgrade_model(self, user_id: Optional[str]) -> bool:
        """Determine if model should be downgraded due to budget."""
        if not user_id:
            return False
        
        budget_status = self.check_budget(user_id, 0.0)
        
        if not budget_status.get("within_budget", True):
            return True
        
        if budget_status.get("remaining", float('inf')) < 10.0:  # Less than $10 remaining
            return True
        
        return False


# Global cost optimizer
cost_optimizer = CostOptimizer()


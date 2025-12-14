"""Cost Forecasting with ML."""
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import structlog
import numpy as np

from database import db

logger = structlog.get_logger()


class CostForecaster:
    """Forecasts future costs using historical data."""
    
    def __init__(self):
        self.logger = logger.bind(component="cost_forecaster")
    
    def forecast(
        self,
        user_id: Optional[str] = None,
        days_ahead: int = 30
    ) -> Dict:
        """
        Forecast costs for the next N days.
        
        Args:
            user_id: Optional user ID to forecast for
            days_ahead: Number of days to forecast
            
        Returns:
            {
                "forecasted_cost": float,
                "forecasted_requests": int,
                "daily_forecasts": List[Dict],
                "confidence": float,
                "trend": str
            }
        """
        # Get historical data
        historical = db.get_daily_costs(days=90)  # Last 90 days
        
        if not historical:
            return {
                "forecasted_cost": 0.0,
                "forecasted_requests": 0,
                "daily_forecasts": [],
                "confidence": 0.0,
                "trend": "insufficient_data"
            }
        
        # Extract costs and dates
        costs = [h.get('total_cost', 0.0) or 0.0 for h in historical]
        requests = [h.get('total_requests', 0) or 0 for h in historical]
        
        if len(costs) < 7:
            return {
                "forecasted_cost": sum(costs) / len(costs) * days_ahead if costs else 0.0,
                "forecasted_requests": sum(requests) / len(requests) * days_ahead if requests else 0,
                "daily_forecasts": [],
                "confidence": 0.3,
                "trend": "insufficient_data"
            }
        
        # Simple linear regression for forecasting
        x = np.arange(len(costs))
        y_cost = np.array(costs)
        y_requests = np.array(requests)
        
        # Calculate trend
        if len(costs) > 1:
            cost_trend = (costs[-1] - costs[0]) / len(costs)
            trend_direction = "increasing" if cost_trend > 0 else "decreasing" if cost_trend < 0 else "stable"
        else:
            trend_direction = "stable"
        
        # Linear regression
        A_cost = np.vstack([x, np.ones(len(x))]).T
        m_cost, b_cost = np.linalg.lstsq(A_cost, y_cost, rcond=None)[0]
        
        A_requests = np.vstack([x, np.ones(len(x))]).T
        m_requests, b_requests = np.linalg.lstsq(A_requests, y_requests, rcond=None)[0]
        
        # Forecast future days
        future_x = np.arange(len(costs), len(costs) + days_ahead)
        forecasted_daily_costs = m_cost * future_x + b_cost
        forecasted_daily_requests = m_requests * future_x + b_requests
        
        # Ensure non-negative
        forecasted_daily_costs = np.maximum(forecasted_daily_costs, 0)
        forecasted_daily_requests = np.maximum(forecasted_daily_requests, 0)
        
        total_forecasted_cost = float(np.sum(forecasted_daily_costs))
        total_forecasted_requests = int(np.sum(forecasted_daily_requests))
        
        # Calculate confidence based on data quality
        variance = np.var(costs)
        mean_cost = np.mean(costs)
        confidence = max(0.0, min(1.0, 1.0 - (variance / (mean_cost + 1.0))))
        
        # Daily forecasts
        daily_forecasts = []
        for i in range(days_ahead):
            daily_forecasts.append({
                "day": i + 1,
                "date": (datetime.now() + timedelta(days=i+1)).isoformat(),
                "forecasted_cost": float(forecasted_daily_costs[i]),
                "forecasted_requests": int(forecasted_daily_requests[i])
            })
        
        return {
            "forecasted_cost": total_forecasted_cost,
            "forecasted_requests": total_forecasted_requests,
            "daily_forecasts": daily_forecasts,
            "confidence": confidence,
            "trend": trend_direction,
            "average_daily_cost": float(np.mean(forecasted_daily_costs)),
            "average_daily_requests": int(np.mean(forecasted_daily_requests))
        }
    
    def detect_anomalies(self, days: int = 7) -> List[Dict]:
        """Detect cost anomalies in recent data."""
        historical = db.get_daily_costs(days=days)
        
        if len(historical) < 3:
            return []
        
        costs = [h.get('total_cost', 0.0) or 0.0 for h in historical]
        mean_cost = np.mean(costs)
        std_cost = np.std(costs)
        
        anomalies = []
        for i, cost in enumerate(costs):
            if std_cost > 0:
                z_score = abs((cost - mean_cost) / std_cost)
                if z_score > 2.0:  # 2 standard deviations
                    anomalies.append({
                        "date": historical[i].get('date'),
                        "cost": cost,
                        "z_score": float(z_score),
                        "severity": "high" if z_score > 3.0 else "medium"
                    })
        
        return anomalies


# Global forecaster
cost_forecaster = CostForecaster()


"""Webhook Notifications."""
import httpx
from typing import List, Dict, Optional
from datetime import datetime
import structlog
import asyncio

from database import db

logger = structlog.get_logger()


class WebhookManager:
    """Manages webhook notifications."""
    
    def __init__(self):
        self.logger = logger.bind(component="webhooks")
        self._initialize_webhooks_table()
    
    def _initialize_webhooks_table(self):
        """Initialize webhooks table."""
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS webhooks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    events TEXT NOT NULL,
                    filters TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
    
    def register_webhook(
        self,
        url: str,
        events: List[str],
        filters: Optional[Dict] = None
    ) -> int:
        """Register a webhook."""
        import json
        
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO webhooks (url, events, filters)
                VALUES (?, ?, ?)
            """, (url, ",".join(events), json.dumps(filters) if filters else None))
            conn.commit()
            return cursor.lastrowid
    
    async def trigger_webhook(
        self,
        event: str,
        data: Dict,
        filters: Optional[Dict] = None
    ):
        """Trigger webhooks for an event."""
        with db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM webhooks
                WHERE is_active = 1 AND events LIKE ?
            """, (f"%{event}%",))
            
            webhooks = cursor.fetchall()
        
        for webhook in webhooks:
            webhook_dict = dict(webhook)
            webhook_events = webhook_dict['events'].split(',')
            
            if event not in webhook_events:
                continue
            
            # Check filters
            webhook_filters = None
            if webhook_dict.get('filters'):
                import json
                webhook_filters = json.loads(webhook_dict['filters'])
            
            if webhook_filters and filters:
                if not self._matches_filters(webhook_filters, filters):
                    continue
            
            # Send webhook asynchronously
            asyncio.create_task(
                self._send_webhook(webhook_dict['url'], event, data)
            )
    
    def _matches_filters(self, webhook_filters: Dict, data_filters: Dict) -> bool:
        """Check if data matches webhook filters."""
        for key, value in webhook_filters.items():
            if key not in data_filters:
                return False
            if data_filters[key] != value:
                return False
        return True
    
    async def _send_webhook(self, url: str, event: str, data: Dict):
        """Send webhook notification."""
        try:
            payload = {
                "event": event,
                "timestamp": datetime.now().isoformat(),
                "data": data
            }
            
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                
                self.logger.info("Webhook sent", url=url, event=event, status=response.status_code)
        except Exception as e:
            self.logger.error("Webhook failed", url=url, event=event, error=str(e))


# Global webhook manager
webhook_manager = WebhookManager()


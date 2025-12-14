"""Event Bus for Asynchronous Event Processing."""
from typing import Dict, List, Optional, Callable, Any
from enum import Enum
import json
import asyncio
import structlog
from datetime import datetime
import httpx

logger = structlog.get_logger()


class EventType(str, Enum):
    """Event types."""
    REQUEST_RECEIVED = "request.received"
    REQUEST_COMPLETED = "request.completed"
    REQUEST_FAILED = "request.failed"
    CACHE_HIT = "cache.hit"
    CACHE_MISS = "cache.miss"
    MODEL_SELECTED = "model.selected"
    FALLBACK_TRIGGERED = "fallback.triggered"
    CIRCUIT_BREAKER_OPENED = "circuit_breaker.opened"
    CIRCUIT_BREAKER_CLOSED = "circuit_breaker.closed"
    SHADOW_TEST_COMPLETED = "shadow_test.completed"
    COST_THRESHOLD_EXCEEDED = "cost.threshold_exceeded"
    BUDGET_ALERT = "budget.alert"
    QUALITY_SCORE_LOW = "quality.score_low"
    INJECTION_DETECTED = "security.injection_detected"
    RATE_LIMIT_EXCEEDED = "rate_limit.exceeded"
    TENANT_POLICY_VIOLATION = "tenant.policy_violation"


class EventBusBackend(str, Enum):
    """Event bus backend types."""
    MEMORY = "memory"
    KAFKA = "kafka"
    RABBITMQ = "rabbitmq"
    REDIS = "redis"


class Event:
    """Event object."""
    
    def __init__(
        self,
        event_type: EventType,
        data: Dict[str, Any],
        tenant_id: Optional[str] = None,
        user_id: Optional[str] = None,
        request_id: Optional[str] = None
    ):
        self.event_type = event_type
        self.data = data
        self.tenant_id = tenant_id
        self.user_id = user_id
        self.request_id = request_id
        self.timestamp = datetime.utcnow().isoformat()
        self.id = f"{event_type.value}_{self.timestamp}_{id(self)}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary."""
        return {
            "id": self.id,
            "event_type": self.event_type.value,
            "data": self.data,
            "tenant_id": self.tenant_id,
            "user_id": self.user_id,
            "request_id": self.request_id,
            "timestamp": self.timestamp
        }
    
    def to_json(self) -> str:
        """Convert event to JSON."""
        return json.dumps(self.to_dict())


class MemoryEventBus:
    """In-memory event bus (for development/testing)."""
    
    def __init__(self):
        self.subscribers: Dict[EventType, List[Callable]] = {}
        self.event_history: List[Event] = []
        self.max_history = 10000
        self.logger = logger.bind(component="event_bus")
    
    async def publish(self, event: Event):
        """Publish an event."""
        self.logger.debug("Event published", event_type=event.event_type.value, event_id=event.id)
        
        # Store in history
        self.event_history.append(event)
        if len(self.event_history) > self.max_history:
            self.event_history.pop(0)
        
        # Notify subscribers
        subscribers = self.subscribers.get(event.event_type, [])
        for subscriber in subscribers:
            try:
                if asyncio.iscoroutinefunction(subscriber):
                    await subscriber(event)
                else:
                    subscriber(event)
            except Exception as e:
                self.logger.error("Subscriber error", error=str(e), event_type=event.event_type.value)
    
    def subscribe(self, event_type: EventType, callback: Callable):
        """Subscribe to event type."""
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        self.subscribers[event_type].append(callback)
        self.logger.info("Subscriber registered", event_type=event_type.value)
    
    def unsubscribe(self, event_type: EventType, callback: Callable):
        """Unsubscribe from event type."""
        if event_type in self.subscribers:
            if callback in self.subscribers[event_type]:
                self.subscribers[event_type].remove(callback)
    
    def get_history(self, event_type: Optional[EventType] = None, limit: int = 100) -> List[Event]:
        """Get event history."""
        events = self.event_history
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        return events[-limit:]


class KafkaEventBus:
    """Kafka event bus implementation."""
    
    def __init__(self, bootstrap_servers: str, topic: str = "llm_gateway_events"):
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self.logger = logger.bind(component="kafka_event_bus")
        # In production, use kafka-python or confluent-kafka
        # For now, fallback to memory
        self.memory_bus = MemoryEventBus()
        self.logger.warning("Kafka not fully implemented, using memory fallback")
    
    async def publish(self, event: Event):
        """Publish event to Kafka."""
        # TODO: Implement actual Kafka publishing
        await self.memory_bus.publish(event)
    
    def subscribe(self, event_type: EventType, callback: Callable):
        """Subscribe to Kafka topic."""
        self.memory_bus.subscribe(event_type, callback)
    
    def unsubscribe(self, event_type: EventType, callback: Callable):
        """Unsubscribe from Kafka topic."""
        self.memory_bus.unsubscribe(event_type, callback)


class RabbitMQEventBus:
    """RabbitMQ event bus implementation."""
    
    def __init__(self, connection_string: str, exchange: str = "llm_gateway"):
        self.connection_string = connection_string
        self.exchange = exchange
        self.logger = logger.bind(component="rabbitmq_event_bus")
        # In production, use aio-pika
        # For now, fallback to memory
        self.memory_bus = MemoryEventBus()
        self.logger.warning("RabbitMQ not fully implemented, using memory fallback")
    
    async def publish(self, event: Event):
        """Publish event to RabbitMQ."""
        # TODO: Implement actual RabbitMQ publishing
        await self.memory_bus.publish(event)
    
    def subscribe(self, event_type: EventType, callback: Callable):
        """Subscribe to RabbitMQ exchange."""
        self.memory_bus.subscribe(event_type, callback)
    
    def unsubscribe(self, event_type: EventType, callback: Callable):
        """Unsubscribe from RabbitMQ exchange."""
        self.memory_bus.unsubscribe(event_type, callback)


class EventBus:
    """Unified event bus interface."""
    
    def __init__(self, backend: EventBusBackend = EventBusBackend.MEMORY, **kwargs):
        self.backend_type = backend
        self.logger = logger.bind(component="event_bus")
        
        if backend == EventBusBackend.MEMORY:
            self.bus = MemoryEventBus()
        elif backend == EventBusBackend.KAFKA:
            self.bus = KafkaEventBus(kwargs.get("bootstrap_servers", "localhost:9092"))
        elif backend == EventBusBackend.RABBITMQ:
            self.bus = RabbitMQEventBus(kwargs.get("connection_string", "amqp://localhost"))
        elif backend == EventBusBackend.REDIS:
            # Redis pub/sub
            self.bus = MemoryEventBus()  # Fallback for now
            self.logger.warning("Redis event bus not fully implemented, using memory fallback")
        else:
            self.bus = MemoryEventBus()
    
    async def publish(self, event: Event):
        """Publish an event."""
        await self.bus.publish(event)
    
    def subscribe(self, event_type: EventType, callback: Callable):
        """Subscribe to event type."""
        self.bus.subscribe(event_type, callback)
    
    def unsubscribe(self, event_type: EventType, callback: Callable):
        """Unsubscribe from event type."""
        self.bus.unsubscribe(event_type, callback)
    
    def get_history(self, event_type: Optional[EventType] = None, limit: int = 100) -> List[Event]:
        """Get event history."""
        if hasattr(self.bus, 'get_history'):
            return self.bus.get_history(event_type, limit)
        return []


# Global event bus instance
event_bus = EventBus(backend=EventBusBackend.MEMORY)


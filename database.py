"""Database layer for persistence (SQLite and PostgreSQL support)."""
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import contextmanager
import structlog
from config import settings

logger = structlog.get_logger()

# Try to import PostgreSQL support
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    POSTGRESQL_AVAILABLE = True
except ImportError:
    POSTGRESQL_AVAILABLE = False

# SQLite fallback
import sqlite3


class Database:
    """Database for persistent storage (PostgreSQL or SQLite)."""
    
    def __init__(
        self,
        db_type: Optional[str] = None,
        db_path: Optional[str] = None,
        postgres_url: Optional[str] = None
    ):
        self.db_type = db_type or getattr(settings, 'database_type', 'sqlite')
        self.db_path = db_path or getattr(settings, 'database_path', 'gateway.db')
        self.postgres_url = postgres_url or getattr(settings, 'postgres_url', None)
        
        self.logger = logger.bind(component="database", db_type=self.db_type)
        
        if self.db_type == 'postgresql' and POSTGRESQL_AVAILABLE:
            if not self.postgres_url:
                self.logger.warning("PostgreSQL URL not configured, falling back to SQLite")
                self.db_type = 'sqlite'
            else:
                self.logger.info("Using PostgreSQL database")
        else:
            if self.db_type == 'postgresql' and not POSTGRESQL_AVAILABLE:
                self.logger.warning("psycopg2 not installed, falling back to SQLite")
            self.db_type = 'sqlite'
            self.logger.info("Using SQLite database", path=self.db_path)
        
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize database schema."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Requests table
            if self.db_type == 'postgresql':
                id_type = "SERIAL PRIMARY KEY"
                auto_increment = ""
            else:
                id_type = "INTEGER PRIMARY KEY AUTOINCREMENT"
                auto_increment = ""
            
            cursor.execute(f"""
                CREATE TABLE IF NOT EXISTS requests (
                    id {id_type},
                    query TEXT NOT NULL,
                    user_id TEXT,
                    complexity_score REAL,
                    complexity_level TEXT,
                    selected_model TEXT,
                    selected_provider TEXT,
                    actual_model TEXT,
                    actual_provider TEXT,
                    tokens_used INTEGER,
                    cost REAL,
                    latency_ms REAL,
                    cached BOOLEAN,
                    fallback_used BOOLEAN,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Shadow test results
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS shadow_tests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id INTEGER,
                    primary_model TEXT,
                    primary_provider TEXT,
                    primary_latency_ms REAL,
                    primary_cost REAL,
                    primary_content TEXT,
                    shadow_model TEXT,
                    shadow_provider TEXT,
                    shadow_latency_ms REAL,
                    shadow_cost REAL,
                    shadow_content TEXT,
                    similarity_score REAL,
                    quality_score REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (request_id) REFERENCES requests(id)
                )
            """)
            
            # Cost tracking (daily aggregates)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_costs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE UNIQUE NOT NULL,
                    total_requests INTEGER DEFAULT 0,
                    total_tokens INTEGER DEFAULT 0,
                    total_cost REAL DEFAULT 0.0,
                    cost_by_provider TEXT,
                    cost_by_model TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Model performance metrics
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS model_performance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    model TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    complexity_level TEXT,
                    total_requests INTEGER DEFAULT 0,
                    success_count INTEGER DEFAULT 0,
                    failure_count INTEGER DEFAULT 0,
                    avg_latency_ms REAL,
                    avg_cost REAL,
                    quality_score REAL,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(model, provider, complexity_level)
                )
            """)
            
            # API keys
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS api_keys (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key_hash TEXT UNIQUE NOT NULL,
                    user_id TEXT,
                    rate_limit_per_minute INTEGER DEFAULT 60,
                    rate_limit_per_day INTEGER DEFAULT 1000,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_used TIMESTAMP
                )
            """)
            
            # Rate limiting tracking
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS rate_limits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    api_key_hash TEXT NOT NULL,
                    window_start TIMESTAMP NOT NULL,
                    request_count INTEGER DEFAULT 0,
                    FOREIGN KEY (api_key_hash) REFERENCES api_keys(key_hash)
                )
            """)
            
            # Prompt templates
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS prompt_templates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    template_id TEXT UNIQUE NOT NULL,
                    name TEXT,
                    description TEXT,
                    template_text TEXT NOT NULL,
                    variables TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Budgets and alerts
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT,
                    budget_amount REAL NOT NULL,
                    period TEXT NOT NULL,
                    current_spend REAL DEFAULT 0.0,
                    alert_threshold REAL DEFAULT 0.8,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            self.logger.info("Database initialized")
    
    @contextmanager
    def _get_connection(self):
        """Get database connection with context manager."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def save_request(self, request_data: Dict[str, Any]) -> int:
        """Save a request to database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO requests (
                    query, user_id, complexity_score, complexity_level,
                    selected_model, selected_provider, actual_model, actual_provider,
                    tokens_used, cost, latency_ms, cached, fallback_used
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                request_data.get('query'),
                request_data.get('user_id'),
                request_data.get('complexity_score'),
                request_data.get('complexity_level'),
                request_data.get('selected_model'),
                request_data.get('selected_provider'),
                request_data.get('actual_model'),
                request_data.get('actual_provider'),
                request_data.get('tokens_used'),
                request_data.get('cost'),
                request_data.get('latency_ms'),
                request_data.get('cached', False),
                request_data.get('fallback_used', False)
            ))
            conn.commit()
            return cursor.lastrowid
    
    def save_shadow_test(self, test_data: Dict[str, Any]) -> int:
        """Save shadow test result."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO shadow_tests (
                    request_id, primary_model, primary_provider,
                    primary_latency_ms, primary_cost, primary_content,
                    shadow_model, shadow_provider,
                    shadow_latency_ms, shadow_cost, shadow_content,
                    similarity_score, quality_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                test_data.get('request_id'),
                test_data.get('primary_model'),
                test_data.get('primary_provider'),
                test_data.get('primary_latency_ms'),
                test_data.get('primary_cost'),
                test_data.get('primary_content'),
                test_data.get('shadow_model'),
                test_data.get('shadow_provider'),
                test_data.get('shadow_latency_ms'),
                test_data.get('shadow_cost'),
                test_data.get('shadow_content'),
                test_data.get('similarity_score'),
                test_data.get('quality_score')
            ))
            conn.commit()
            return cursor.lastrowid
    
    def update_model_performance(
        self,
        model: str,
        provider: str,
        complexity_level: str,
        success: bool,
        latency_ms: float,
        cost: float,
        quality_score: Optional[float] = None
    ):
        """Update model performance metrics."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Get existing record
            cursor.execute("""
                SELECT * FROM model_performance
                WHERE model = ? AND provider = ? AND complexity_level = ?
            """, (model, provider, complexity_level))
            
            existing = cursor.fetchone()
            
            if existing:
                # Update existing
                total_requests = existing['total_requests'] + 1
                success_count = existing['success_count'] + (1 if success else 0)
                failure_count = existing['failure_count'] + (0 if success else 1)
                
                # Calculate running average
                avg_latency = (
                    (existing['avg_latency_ms'] * existing['total_requests'] + latency_ms) / total_requests
                )
                avg_cost = (
                    (existing['avg_cost'] * existing['total_requests'] + cost) / total_requests
                )
                
                cursor.execute("""
                    UPDATE model_performance
                    SET total_requests = ?,
                        success_count = ?,
                        failure_count = ?,
                        avg_latency_ms = ?,
                        avg_cost = ?,
                        quality_score = COALESCE(?, quality_score),
                        last_updated = CURRENT_TIMESTAMP
                    WHERE model = ? AND provider = ? AND complexity_level = ?
                """, (
                    total_requests, success_count, failure_count,
                    avg_latency, avg_cost, quality_score,
                    model, provider, complexity_level
                ))
            else:
                # Insert new
                cursor.execute("""
                    INSERT INTO model_performance (
                        model, provider, complexity_level,
                        total_requests, success_count, failure_count,
                        avg_latency_ms, avg_cost, quality_score
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    model, provider, complexity_level,
                    1, 1 if success else 0, 0 if success else 1,
                    latency_ms, cost, quality_score
                ))
            
            conn.commit()
    
    def get_model_performance(
        self,
        complexity_level: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get model performance metrics."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            if complexity_level:
                cursor.execute("""
                    SELECT * FROM model_performance
                    WHERE complexity_level = ?
                    ORDER BY quality_score DESC, avg_cost ASC
                """, (complexity_level,))
            else:
                cursor.execute("""
                    SELECT * FROM model_performance
                    ORDER BY quality_score DESC, avg_cost ASC
                """)
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_daily_costs(self, days: int = 30) -> List[Dict[str, Any]]:
        """Get daily cost aggregates."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM daily_costs
                ORDER BY date DESC
                LIMIT ?
            """, (days,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def aggregate_daily_costs(self, date: str):
        """Aggregate costs for a specific date."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Get all requests for the date
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_requests,
                    SUM(tokens_used) as total_tokens,
                    SUM(cost) as total_cost,
                    selected_provider,
                    actual_model
                FROM requests
                WHERE DATE(created_at) = ?
                GROUP BY selected_provider, actual_model
            """, (date,))
            
            results = cursor.fetchall()
            
            total_requests = sum(r['total_requests'] for r in results)
            total_tokens = sum(r['total_tokens'] or 0 for r in results)
            total_cost = sum(r['total_cost'] or 0.0 for r in results)
            
            cost_by_provider = {}
            cost_by_model = {}
            
            for r in results:
                provider = r['selected_provider']
                model = r['actual_model']
                cost = r['total_cost'] or 0.0
                
                cost_by_provider[provider] = cost_by_provider.get(provider, 0.0) + cost
                cost_by_model[model] = cost_by_model.get(model, 0.0) + cost
            
            # Insert or update daily aggregate
            cursor.execute("""
                INSERT INTO daily_costs (
                    date, total_requests, total_tokens, total_cost,
                    cost_by_provider, cost_by_model
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(date) DO UPDATE SET
                    total_requests = ?,
                    total_tokens = ?,
                    total_cost = ?,
                    cost_by_provider = ?,
                    cost_by_model = ?
            """, (
                date, total_requests, total_tokens, total_cost,
                json.dumps(cost_by_provider), json.dumps(cost_by_model),
                total_requests, total_tokens, total_cost,
                json.dumps(cost_by_provider), json.dumps(cost_by_model)
            ))
            
            conn.commit()


# Global database instance
db = Database()


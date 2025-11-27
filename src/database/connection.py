"""
Database connection management with connection pooling
"""
from sqlalchemy import create_engine, text
from sqlalchemy.pool import QueuePool
from contextlib import contextmanager
import logging
from typing import Optional

from src.config import (
    DATABASE_URL,
    DB_POOL_SIZE,
    DB_POOL_MAX_OVERFLOW,
    DB_POOL_TIMEOUT,
    QUERY_TIMEOUT_SECONDS
)

logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Manages PostgreSQL database connections with pooling"""

    _engine: Optional[object] = None

    @classmethod
    def get_engine(cls):
        """Get or create database engine with connection pooling"""
        if cls._engine is None:
            logger.info("Creating database engine...")
            cls._engine = create_engine(
                DATABASE_URL,
                poolclass=QueuePool,
                pool_size=DB_POOL_SIZE,
                max_overflow=DB_POOL_MAX_OVERFLOW,
                pool_timeout=DB_POOL_TIMEOUT,
                pool_pre_ping=True,  # Verify connections before using
                echo=False  # Set to True for SQL debugging
            )
            logger.info("Database engine created successfully")
        return cls._engine

    @classmethod
    @contextmanager
    def get_connection(cls):
        """Context manager for database connections"""
        engine = cls.get_engine()
        connection = engine.connect()
        try:
            yield connection
        except Exception as e:
            logger.error(f"Database error: {e}")
            raise
        finally:
            connection.close()

    @classmethod
    def test_connection(cls) -> bool:
        """Test database connectivity"""
        try:
            with cls.get_connection() as conn:
                result = conn.execute(text("SELECT 1"))
                result.fetchone()
                logger.info("Database connection test successful")
                return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False

    @classmethod
    def execute_query(cls, query, params: Optional[dict] = None, timeout: Optional[int] = None):
        """
        Execute a SQL query with timeout

        Args:
            query: SQL query (string or SQLAlchemy construct)
            params: Query parameters for parameterized queries
            timeout: Query timeout in seconds (default: QUERY_TIMEOUT_SECONDS)

        Returns:
            List of result rows as dictionaries
        """
        if timeout is None:
            timeout = QUERY_TIMEOUT_SECONDS

        try:
            with cls.get_connection() as conn:
                # Set statement timeout
                conn.execute(text(f"SET statement_timeout = {timeout * 1000}"))  # milliseconds

                # Execute query
                if isinstance(query, str):
                    query = text(query)

                result = conn.execute(query, params or {})

                # Fetch all results and convert to dictionaries
                rows = []
                for row in result:
                    # Convert row to dictionary
                    row_dict = dict(row._mapping)
                    rows.append(row_dict)

                logger.info(f"Query executed successfully, returned {len(rows)} rows")
                return rows

        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise


# Initialize on module import
def init_database():
    """Initialize database connection"""
    try:
        if DatabaseConnection.test_connection():
            logger.info("Database initialized successfully")
            return True
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        return False

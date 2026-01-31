"""Database connection management."""

import logging
from contextlib import contextmanager
from typing import Generator

import psycopg2
from psycopg2.extensions import connection as PgConnection

from cmi.config import get_settings

logger = logging.getLogger(__name__)


def get_connection() -> PgConnection:
    """Create a new database connection.

    Returns:
        A psycopg2 connection object.

    Raises:
        psycopg2.OperationalError: If connection fails.
    """
    settings = get_settings()
    logger.debug(f"Connecting to database at {settings.postgres_host}:{settings.postgres_port}")

    conn = psycopg2.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        user=settings.postgres_user,
        password=settings.postgres_password,
        dbname=settings.postgres_db,
    )
    return conn


@contextmanager
def get_connection_context() -> Generator[PgConnection, None, None]:
    """Context manager for database connections.

    Yields:
        A psycopg2 connection object.

    Example:
        >>> with get_connection_context() as conn:
        ...     with conn.cursor() as cur:
        ...         cur.execute("SELECT 1")
    """
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()
        logger.debug("Database connection closed")


def test_connection() -> bool:
    """Test database connectivity.

    Returns:
        True if connection successful, False otherwise.
    """
    try:
        with get_connection_context() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                result = cur.fetchone()
                return result == (1,)
    except psycopg2.Error as e:
        logger.error(f"Database connection test failed: {e}")
        return False

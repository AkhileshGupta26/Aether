"""
Database configuration and connection management
"""
from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional
import os
import logging

logger = logging.getLogger(__name__)


class DatabaseConfig:
    """Database configuration settings"""

    def __init__(self):
        self.mongo_url: str = os.getenv("MONGO_URL", "mongodb://localhost:27017")
        self.db_name: str = os.getenv("DB_NAME", "aether")
        self.max_pool_size: int = int(os.getenv("MONGO_MAX_POOL_SIZE", "100"))
        self.min_pool_size: int = int(os.getenv("MONGO_MIN_POOL_SIZE", "10"))
        self.max_idle_time_ms: int = int(os.getenv("MONGO_MAX_IDLE_TIME_MS", "10000"))
        self.server_selection_timeout_ms: int = int(
            os.getenv("MONGO_SERVER_SELECTION_TIMEOUT_MS", "5000")
        )
        self.connect_timeout_ms: int = int(os.getenv("MONGO_CONNECT_TIMEOUT_MS", "5000"))
        self.retry_writes: bool = os.getenv("MONGO_RETRY_WRITES", "true").lower() == "true"
        self.retry_reads: bool = os.getenv("MONGO_RETRY_READS", "true").lower() == "true"


class DatabaseManager:
    """Database connection manager with pooling"""

    def __init__(self, config: Optional[DatabaseConfig] = None):
        self.config = config or DatabaseConfig()
        self.client: Optional[AsyncIOMotorClient] = None
        self.db = None

    async def connect(self) -> None:
        """Establish database connection with pooling"""
        if self.client is not None:
            logger.warning("Database already connected")
            return

        try:
            self.client = AsyncIOMotorClient(
                self.config.mongo_url,
                maxPoolSize=self.config.max_pool_size,
                minPoolSize=self.config.min_pool_size,
                maxIdleTimeMS=self.config.max_idle_time_ms,
                serverSelectionTimeoutMS=self.config.server_selection_timeout_ms,
                connectTimeoutMS=self.config.connect_timeout_ms,
                retryWrites=self.config.retry_writes,
                retryReads=self.config.retry_reads,
            )

            # Test connection
            await self.client.admin.command('ping')

            self.db = self.client[self.config.db_name]
            logger.info(f"Connected to MongoDB database: {self.config.db_name}")

        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise

    async def disconnect(self) -> None:
        """Close database connection"""
        if self.client is not None:
            self.client.close()
            self.client = None
            self.db = None
            logger.info("Disconnected from MongoDB")

    async def health_check(self) -> bool:
        """Check database health"""
        try:
            if self.client is None:
                return False

            await self.client.admin.command('ping')
            return True

        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False

    def get_database(self):
        """Get database instance"""
        if self.db is None:
            raise RuntimeError("Database not connected. Call connect() first.")
        return self.db


# Global database manager instance
db_manager = DatabaseManager()


async def get_database():
    """Get database instance (dependency injection)"""
    return db_manager.get_database()


async def init_database():
    """Initialize database connection"""
    await db_manager.connect()


async def close_database():
    """Close database connection"""
    await db_manager.disconnect()
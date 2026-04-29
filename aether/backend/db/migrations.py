"""
Database migration management for MongoDB
"""
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class DatabaseMigration:
    """Base class for database migrations"""

    def __init__(self, name: str, version: int):
        self.name = name
        self.version = version

    async def up(self, db) -> None:
        """Apply migration"""
        raise NotImplementedError

    async def down(self, db) -> None:
        """Rollback migration"""
        raise NotImplementedError


class CreateProjectsCollection(DatabaseMigration):
    """Create projects collection with indexes"""

    def __init__(self):
        super().__init__("create_projects_collection", 1)

    async def up(self, db) -> None:
        """Create projects collection and indexes"""
        # Create collection
        await db.create_collection("projects")

        # Create indexes
        await db.projects.create_index([("user_id", 1)])
        await db.projects.create_index([("created_at", -1)])
        await db.projects.create_index([("updated_at", -1)])

        logger.info(f"Migration {self.name} applied successfully")

    async def down(self, db) -> None:
        """Drop projects collection"""
        await db.projects.drop()
        logger.info(f"Migration {self.name} rolled back successfully")


class CreateAgentLogsCollection(DatabaseMigration):
    """Create agent_logs collection with indexes"""

    def __init__(self):
        super().__init__("create_agent_logs_collection", 2)

    async def up(self, db) -> None:
        """Create agent_logs collection and indexes"""
        await db.create_collection("agent_logs")

        # Create indexes
        await db.agent_logs.create_index([("project_id", 1)])
        await db.agent_logs.create_index([("created_at", -1)])
        await db.agent_logs.create_index([("project_id", 1), ("created_at", -1)])

        logger.info(f"Migration {self.name} applied successfully")

    async def down(self, db) -> None:
        """Drop agent_logs collection"""
        await db.agent_logs.drop()
        logger.info(f"Migration {self.name} rolled back successfully")


class CreateStatusChecksCollection(DatabaseMigration):
    """Create status_checks collection with indexes"""

    def __init__(self):
        super().__init__("create_status_checks_collection", 3)

    async def up(self, db) -> None:
        """Create status_checks collection and indexes"""
        await db.create_collection("status_checks")

        # Create indexes
        await db.status_checks.create_index([("client_name", 1)])
        await db.status_checks.create_index([("timestamp", -1)])

        logger.info(f"Migration {self.name} applied successfully")

    async def down(self, db) -> None:
        """Drop status_checks collection"""
        await db.status_checks.drop()
        logger.info(f"Migration {self.name} rolled back successfully")


class CreateUsersCollection(DatabaseMigration):
    """Create users collection with indexes"""

    def __init__(self):
        super().__init__("create_users_collection", 4)

    async def up(self, db) -> None:
        """Create users collection and indexes"""
        await db.create_collection("users")

        # Create indexes
        await db.users.create_index([("id", 1)], unique=True)
        await db.users.create_index([("github_username", 1)])

        logger.info(f"Migration {self.name} applied successfully")

    async def down(self, db) -> None:
        """Drop users collection"""
        await db.users.drop()
        logger.info(f"Migration {self.name} rolled back successfully")


class MigrationManager:
    """Manage database migrations"""

    def __init__(self, client: AsyncIOMotorClient, db_name: str):
        self.client = client
        self.db_name = db_name
        self.db = client[db_name]
        self.migrations: List[DatabaseMigration] = [
            CreateProjectsCollection(),
            CreateAgentLogsCollection(),
            CreateStatusChecksCollection(),
            CreateUsersCollection(),
        ]

    async def get_applied_migrations(self) -> List[Dict[str, Any]]:
        """Get list of applied migrations"""
        try:
            migrations = await self.db.migrations.find().to_list(None)
            return migrations
        except Exception:
            # Migrations collection doesn't exist yet
            return []

    async def apply_migrations(self) -> None:
        """Apply all pending migrations"""
        applied = await self.get_applied_migrations()
        applied_versions = {m["version"] for m in applied}

        for migration in self.migrations:
            if migration.version not in applied_versions:
                logger.info(f"Applying migration: {migration.name}")
                await migration.up(self.db)

                # Record migration
                await self.db.migrations.insert_one({
                    "name": migration.name,
                    "version": migration.version,
                    "applied_at": datetime.utcnow()
                })
            else:
                logger.info(f"Migration {migration.name} already applied")

    async def rollback_migration(self, version: int) -> None:
        """Rollback a specific migration"""
        applied = await self.get_applied_migrations()
        applied_versions = {m["version"] for m in applied}

        if version not in applied_versions:
            raise ValueError(f"Migration version {version} not applied")

        migration = next((m for m in self.migrations if m.version == version), None)
        if not migration:
            raise ValueError(f"Migration version {version} not found")

        logger.info(f"Rolling back migration: {migration.name}")
        await migration.down(self.db)

        # Remove migration record
        await self.db.migrations.delete_one({"version": version})


async def run_migrations(mongo_url: str, db_name: str) -> None:
    """Run all pending migrations"""
    client = AsyncIOMotorClient(mongo_url)
    try:
        manager = MigrationManager(client, db_name)
        await manager.apply_migrations()
        logger.info("All migrations applied successfully")
    finally:
        client.close()
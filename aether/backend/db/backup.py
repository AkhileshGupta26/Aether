"""
MongoDB backup and restore utilities
"""
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
from pathlib import Path
import json
import gzip
import logging
from typing import Optional
import os

logger = logging.getLogger(__name__)


class MongoDBBackup:
    """MongoDB backup and restore manager"""

    def __init__(self, mongo_url: str, db_name: str, backup_dir: str = "backups"):
        self.mongo_url = mongo_url
        self.db_name = db_name
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    async def backup_collection(
        self,
        collection_name: str,
        backup_name: Optional[str] = None
    ) -> str:
        """Backup a single collection to JSON file"""
        if not backup_name:
            backup_name = f"{collection_name}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"

        backup_file = self.backup_dir / f"{backup_name}.json.gz"

        try:
            client = AsyncIOMotorClient(self.mongo_url)
            db = client[self.db_name]
            collection = db[collection_name]

            # Get all documents
            cursor = collection.find({})
            documents = await cursor.to_list(None)

            # Write to compressed JSON
            with gzip.open(backup_file, 'wt', encoding='utf-8') as f:
                json.dump(documents, f, default=str, indent=2)

            logger.info(f"Backed up {len(documents)} documents from {collection_name} to {backup_file}")
            return str(backup_file)

        except Exception as e:
            logger.error(f"Failed to backup collection {collection_name}: {e}")
            raise
        finally:
            client.close()

    async def backup_database(self, backup_name: Optional[str] = None) -> str:
        """Backup entire database"""
        if not backup_name:
            backup_name = f"{self.db_name}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"

        backup_dir = self.backup_dir / backup_name
        backup_dir.mkdir(parents=True, exist_ok=True)

        try:
            client = AsyncIOMotorClient(self.mongo_url)
            db = client[self.db_name]

            # Get all collection names
            collections = await db.list_collection_names()

            # Backup each collection
            for collection_name in collections:
                await self.backup_collection(collection_name, str(backup_dir / collection_name))

            logger.info(f"Database backup completed: {backup_dir}")
            return str(backup_dir)

        except Exception as e:
            logger.error(f"Failed to backup database: {e}")
            raise
        finally:
            client.close()

    async def restore_collection(
        self,
        backup_file: str,
        collection_name: str,
        drop_existing: bool = False
    ) -> int:
        """Restore a single collection from backup file"""
        backup_path = Path(backup_file)

        if not backup_path.exists():
            raise FileNotFoundError(f"Backup file not found: {backup_file}")

        try:
            client = AsyncIOMotorClient(self.mongo_url)
            db = client[self.db_name]
            collection = db[collection_name]

            # Drop existing collection if requested
            if drop_existing:
                await collection.drop()
                logger.info(f"Dropped existing collection: {collection_name}")

            # Read backup file
            with gzip.open(backup_path, 'rt', encoding='utf-8') as f:
                documents = json.load(f)

            # Insert documents
            if documents:
                await collection.insert_many(documents)

            logger.info(f"Restored {len(documents)} documents to {collection_name}")
            return len(documents)

        except Exception as e:
            logger.error(f"Failed to restore collection {collection_name}: {e}")
            raise
        finally:
            client.close()

    async def restore_database(self, backup_dir: str, drop_existing: bool = False) -> int:
        """Restore entire database from backup directory"""
        backup_path = Path(backup_dir)

        if not backup_path.exists() or not backup_path.is_dir():
            raise NotADirectoryError(f"Backup directory not found: {backup_dir}")

        try:
            total_documents = 0

            # Find all backup files
            backup_files = list(backup_path.glob("*.json.gz"))

            for backup_file in backup_files:
                collection_name = backup_file.stem
                documents = await self.restore_collection(
                    str(backup_file),
                    collection_name,
                    drop_existing
                )
                total_documents += documents

            logger.info(f"Database restore completed: {total_documents} documents restored")
            return total_documents

        except Exception as e:
            logger.error(f"Failed to restore database: {e}")
            raise

    async def list_backups(self) -> list:
        """List all available backups"""
        backups = []

        if self.backup_dir.exists():
            for item in self.backup_dir.iterdir():
                if item.is_dir():
                    backups.append({
                        "name": item.name,
                        "path": str(item),
                        "created_at": datetime.fromtimestamp(item.stat().st_ctime).isoformat(),
                        "type": "database"
                    })
                elif item.suffix == ".gz":
                    backups.append({
                        "name": item.name,
                        "path": str(item),
                        "created_at": datetime.fromtimestamp(item.stat().st_ctime).isoformat(),
                        "type": "collection"
                    })

        return sorted(backups, key=lambda x: x["created_at"], reverse=True)

    async def cleanup_old_backups(self, keep_days: int = 30) -> int:
        """Remove backups older than specified days"""
        cutoff_time = datetime.now().timestamp() - (keep_days * 24 * 60 * 60)
        removed_count = 0

        try:
            for item in self.backup_dir.iterdir():
                if item.stat().st_ctime < cutoff_time:
                    if item.is_dir():
                        import shutil
                        shutil.rmtree(item)
                    else:
                        item.unlink()
                    removed_count += 1
                    logger.info(f"Removed old backup: {item.name}")

            logger.info(f"Cleanup completed: {removed_count} backups removed")
            return removed_count

        except Exception as e:
            logger.error(f"Failed to cleanup old backups: {e}")
            raise


async def create_backup(mongo_url: str, db_name: str) -> str:
    """Create a database backup"""
    backup = MongoDBBackup(mongo_url, db_name)
    return await backup.backup_database()


async def restore_backup(mongo_url: str, db_name: str, backup_dir: str) -> int:
    """Restore a database from backup"""
    backup = MongoDBBackup(mongo_url, db_name)
    return await backup.restore_database(backup_dir)
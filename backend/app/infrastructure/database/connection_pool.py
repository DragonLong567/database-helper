from typing import Optional

from app.domain.connection.entity import DatabaseConnection, DatabaseType
from app.infrastructure.database.base_adapter import DatabaseAdapter
from app.infrastructure.database.postgresql_adapter import PostgreSQLAdapter
from app.infrastructure.database.mysql_adapter import MySQLAdapter
from app.infrastructure.database.redis_adapter import RedisAdapter


class ConnectionPool:
    _adapters: dict[int, DatabaseAdapter] = {}

    @classmethod
    def get_adapter(cls, connection: DatabaseConnection) -> DatabaseAdapter:
        if connection.id in cls._adapters:
            return cls._adapters[connection.id]

        adapter = cls.create_adapter(connection)
        cls._adapters[connection.id] = adapter
        return adapter

    @classmethod
    def create_adapter(cls, connection: DatabaseConnection) -> DatabaseAdapter:
        params = connection.params
        if connection.db_type == DatabaseType.POSTGRESQL:
            return PostgreSQLAdapter(
                host=params.host,
                port=params.port,
                username=params.username,
                password=params.password,
                database=params.database,
            )
        elif connection.db_type == DatabaseType.MYSQL:
            return MySQLAdapter(
                host=params.host,
                port=params.port,
                username=params.username,
                password=params.password,
                database=params.database,
            )
        elif connection.db_type == DatabaseType.REDIS:
            return RedisAdapter(
                host=params.host,
                port=params.port,
                password=params.password,
                db=int(params.database) if params.database else 0,
            )
        raise ValueError(f"Unsupported database type: {connection.db_type}")

    @classmethod
    async def remove_adapter(cls, connection_id: int) -> None:
        if connection_id in cls._adapters:
            adapter = cls._adapters[connection_id]
            await adapter.disconnect()
            del cls._adapters[connection_id]

    @classmethod
    async def clear_all(cls) -> None:
        for adapter in cls._adapters.values():
            await adapter.disconnect()
        cls._adapters.clear()
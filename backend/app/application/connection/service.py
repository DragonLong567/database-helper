from typing import List, Optional
from sqlalchemy.orm import Session

from app.domain.connection.entity import DatabaseConnection, DatabaseType, ConnectionParams
from app.domain.connection.repository import ConnectionRepository
from app.infrastructure.persistence.repositories import ConnectionRepositoryImpl
from app.infrastructure.database.connection_pool import ConnectionPool
from app.application.connection.dto import (
    ConnectionCreateDTO,
    ConnectionUpdateDTO,
    ConnectionResponseDTO,
    TestConnectionDTO,
)


class ConnectionService:
    def __init__(self, db: Session):
        self.repository: ConnectionRepository = ConnectionRepositoryImpl(db)

    async def create_connection(self, dto: ConnectionCreateDTO) -> ConnectionResponseDTO:
        connection = DatabaseConnection(
            name=dto.name,
            db_type=DatabaseType(dto.db_type),
            params=ConnectionParams(
                host=dto.host,
                port=dto.port,
                username=dto.username,
                password=dto.password,
                database=dto.database,
            ),
        )
        saved = await self.repository.save(connection)
        return self._to_response(saved)

    async def get_connections(self) -> List[ConnectionResponseDTO]:
        connections = await self.repository.find_all()
        return [self._to_response(c) for c in connections]

    async def get_connection(self, id: int) -> Optional[ConnectionResponseDTO]:
        connection = await self.repository.find_by_id(id)
        if not connection:
            return None
        return self._to_response(connection)

    async def update_connection(self, id: int, dto: ConnectionUpdateDTO) -> Optional[ConnectionResponseDTO]:
        connection = await self.repository.find_by_id(id)
        if not connection:
            return None

        if dto.name:
            connection.name = dto.name
        if dto.is_active is not None:
            if dto.is_active:
                connection.activate()
            else:
                connection.deactivate()

        new_params = ConnectionParams(
            host=dto.host or connection.params.host,
            port=dto.port or connection.params.port,
            username=dto.username or connection.params.username,
            password=dto.password or connection.params.password,
            database=dto.database or connection.params.database,
        )
        connection.update_params(new_params)

        await self.repository.save(connection)
        await ConnectionPool.remove_adapter(id)
        return self._to_response(connection)

    async def delete_connection(self, id: int) -> bool:
        connection = await self.repository.find_by_id(id)
        if not connection:
            return False
        await ConnectionPool.remove_adapter(id)
        await self.repository.delete(id)
        return True

    async def test_connection(self, dto: TestConnectionDTO) -> bool:
        params = ConnectionParams(
            host=dto.host,
            port=dto.port,
            username=dto.username,
            password=dto.password,
            database=dto.database,
        )
        temp_connection = DatabaseConnection(
            name="test",
            db_type=DatabaseType(dto.db_type),
            params=params,
        )
        adapter = ConnectionPool.create_adapter(temp_connection)
        return await adapter.test_connection()

    def _to_response(self, connection: DatabaseConnection) -> ConnectionResponseDTO:
        return ConnectionResponseDTO(
            id=connection.id,
            name=connection.name,
            db_type=connection.db_type.value,
            host=connection.params.host,
            port=connection.params.port,
            username=connection.params.username,
            database=connection.params.database,
            is_active=connection.is_active,
            created_at=connection.created_at,
            updated_at=connection.updated_at,
        )
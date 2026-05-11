from typing import List, Optional
from sqlalchemy.orm import Session

from app.domain.connection.entity import DatabaseConnection, DatabaseType, ConnectionParams
from app.domain.connection.repository import ConnectionRepository, QueryHistoryRepository
from app.domain.query.entity import QueryHistory
from app.infrastructure.persistence.models import ConnectionModel, QueryHistoryModel


class ConnectionRepositoryImpl(ConnectionRepository):
    def __init__(self, db: Session):
        self.db = db

    async def save(self, connection: DatabaseConnection) -> DatabaseConnection:
        if connection.id:
            # 更新现有记录
            model = self.db.query(ConnectionModel).filter(ConnectionModel.id == connection.id).first()
            if model:
                model.name = connection.name
                model.db_type = connection.db_type
                model.host = connection.params.host
                model.port = connection.params.port
                model.username = connection.params.username
                model.password = connection.params.password
                model.database = connection.params.database
                model.is_active = connection.is_active
                self.db.commit()
                self.db.refresh(model)
                return connection
        # 新增记录
        model = ConnectionModel(
            name=connection.name,
            db_type=connection.db_type,
            host=connection.params.host,
            port=connection.params.port,
            username=connection.params.username,
            password=connection.params.password,
            database=connection.params.database,
            is_active=connection.is_active,
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        connection.id = model.id
        return connection

    async def find_by_id(self, id: int) -> Optional[DatabaseConnection]:
        model = self.db.query(ConnectionModel).filter(ConnectionModel.id == id).first()
        if not model:
            return None
        return self._to_entity(model)

    async def find_all(self) -> List[DatabaseConnection]:
        models = self.db.query(ConnectionModel).all()
        return [self._to_entity(m) for m in models]

    async def delete(self, id: int) -> None:
        model = self.db.query(ConnectionModel).filter(ConnectionModel.id == id).first()
        if model:
            self.db.delete(model)
            self.db.commit()

    def _to_entity(self, model: ConnectionModel) -> DatabaseConnection:
        return DatabaseConnection(
            id=model.id,
            name=model.name,
            db_type=model.db_type,
            params=ConnectionParams(
                host=model.host,
                port=model.port,
                username=model.username,
                password=model.password,
                database=model.database,
            ),
            is_active=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class QueryHistoryRepositoryImpl(QueryHistoryRepository):
    def __init__(self, db: Session):
        self.db = db

    async def save(self, history: QueryHistory) -> None:
        model = QueryHistoryModel(
            connection_id=history.connection_id,
            sql=history.sql,
            executed_at=history.executed_at,
            execution_time_ms=history.execution_time_ms,
            rows_returned=history.rows_returned,
            has_error=history.has_error,
            error_message=history.error_message,
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        history.id = model.id

    async def find_by_connection(
        self, connection_id: int, limit: int = 50
    ) -> List[QueryHistory]:
        models = (
            self.db.query(QueryHistoryModel)
            .filter(QueryHistoryModel.connection_id == connection_id)
            .order_by(QueryHistoryModel.executed_at.desc())
            .limit(limit)
            .all()
        )
        return [self._to_entity(m) for m in models]

    async def delete(self, id: int) -> None:
        model = self.db.query(QueryHistoryModel).filter(QueryHistoryModel.id == id).first()
        if model:
            self.db.delete(model)
            self.db.commit()

    def _to_entity(self, model: QueryHistoryModel) -> QueryHistory:
        return QueryHistory(
            id=model.id,
            connection_id=model.connection_id,
            sql=model.sql,
            executed_at=model.executed_at,
            execution_time_ms=model.execution_time_ms,
            rows_returned=model.rows_returned,
            has_error=model.has_error,
            error_message=model.error_message,
        )
from typing import List, Optional
from sqlalchemy.orm import Session

from app.domain.connection.entity import DatabaseConnection
from app.domain.query.entity import QueryHistory
from app.domain.connection.repository import ConnectionRepository, QueryHistoryRepository
from app.infrastructure.persistence.repositories import ConnectionRepositoryImpl, QueryHistoryRepositoryImpl
from app.infrastructure.database.connection_pool import ConnectionPool
from app.application.database.dto import (
    TableDataRequestDTO,
    QueryResultDTO,
    TableInfoDTO,
    SchemaListDTO,
    TableListDTO,
    RowUpdateDTO,
    RowDeleteDTO,
    RowOperationResultDTO,
)
from app.application.query.dto import QueryHistoryDTO, QueryHistoryListDTO


class DatabaseService:
    def __init__(self, db: Session):
        self.connection_repo: ConnectionRepository = ConnectionRepositoryImpl(db)
        self.query_repo: QueryHistoryRepository = QueryHistoryRepositoryImpl(db)

    async def get_schemas(self, connection_id: int) -> SchemaListDTO:
        connection = await self.connection_repo.find_by_id(connection_id)
        if not connection:
            raise ValueError("Connection not found")

        adapter = ConnectionPool.get_adapter(connection)
        await adapter.connect()
        schemas = await adapter.get_schemas()
        return SchemaListDTO(schemas=schemas)

    async def get_tables(self, connection_id: int, schema: Optional[str] = None) -> TableListDTO:
        connection = await self.connection_repo.find_by_id(connection_id)
        if not connection:
            raise ValueError("Connection not found")

        adapter = ConnectionPool.get_adapter(connection)
        await adapter.connect()
        tables = await adapter.get_tables(schema)
        return TableListDTO(tables=tables)

    async def get_table_detail(
        self, connection_id: int, table_name: str, schema: Optional[str] = None
    ) -> TableInfoDTO:
        connection = await self.connection_repo.find_by_id(connection_id)
        if not connection:
            raise ValueError("Connection not found")

        adapter = ConnectionPool.get_adapter(connection)
        await adapter.connect()
        table = await adapter.get_table_detail(table_name, schema)

        # 处理字典返回值
        return TableInfoDTO(
            name=table.get("name", table_name),
            schema=table.get("schema", schema or ""),
            columns=table.get("columns", []),
            indexes=table.get("indexes", []),
            row_count=table.get("row_count") or table.get("size"),
        )

    async def get_table_data(self, dto: TableDataRequestDTO) -> QueryResultDTO:
        connection = await self.connection_repo.find_by_id(dto.connection_id)
        if not connection:
            raise ValueError("Connection not found")

        adapter = ConnectionPool.get_adapter(connection)
        await adapter.connect()
        table_data = await adapter.get_table_data(
            dto.table_name,
            dto.schema,
            dto.page,
            dto.page_size,
            dto.order_by,
            dto.order_desc,
        )

        # 处理适配器返回的字典数据
        return QueryResultDTO(
            columns=table_data.get("columns", []),
            rows=table_data.get("rows", []),
            row_count=table_data.get("row_count", 0),
            returned_rows=table_data.get("returned_rows", 0),
            truncated=table_data.get("truncated", False),
            execution_time_ms=table_data.get("execution_time_ms", 0),
            has_error=table_data.get("has_error", False),
            error_message=table_data.get("error_message"),
        )

    async def execute_query(self, connection_id: int, sql: str, schema: Optional[str] = None, limit: int = 1000, timeout: float = 30.0) -> QueryResultDTO:
        connection = await self.connection_repo.find_by_id(connection_id)
        if not connection:
            raise ValueError("Connection not found")

        adapter = ConnectionPool.get_adapter(connection)
        await adapter.connect()
        result = await adapter.execute_query(sql, schema, limit, timeout)

        history = QueryHistory(
            connection_id=connection_id,
            sql=sql,
            execution_time_ms=result["execution_time_ms"],
            rows_returned=result["returned_rows"],
            has_error=result["has_error"],
            error_message=result["error_message"],
        )
        await self.query_repo.save(history)

        return QueryResultDTO(**result)

    async def get_query_history(
        self, connection_id: int, limit: int = 50
    ) -> QueryHistoryListDTO:
        histories = await self.query_repo.find_by_connection(connection_id, limit)
        return QueryHistoryListDTO(
            items=[
                QueryHistoryDTO(
                    id=h.id,
                    connection_id=h.connection_id,
                    sql=h.sql,
                    executed_at=h.executed_at,
                    execution_time_ms=h.execution_time_ms,
                    rows_returned=h.rows_returned,
                    has_error=h.has_error,
                    error_message=h.error_message,
                )
                for h in histories
            ],
            total=len(histories),
        )

    async def update_row(self, dto: RowUpdateDTO) -> RowOperationResultDTO:
        connection = await self.connection_repo.find_by_id(dto.connection_id)
        if not connection:
            raise ValueError("Connection not found")

        adapter = ConnectionPool.get_adapter(connection)
        await adapter.connect()
        result = await adapter.update_row(
            dto.table_name,
            dto.primary_keys,
            dto.new_values,
            dto.schema,
        )

        return RowOperationResultDTO(
            success=result.get("success", False),
            affected_rows=result.get("affected_rows", 0),
            execution_time_ms=result.get("execution_time_ms", 0),
            has_error=result.get("has_error", False),
            error_message=result.get("error_message"),
        )

    async def delete_row(self, dto: RowDeleteDTO) -> RowOperationResultDTO:
        connection = await self.connection_repo.find_by_id(dto.connection_id)
        if not connection:
            raise ValueError("Connection not found")

        adapter = ConnectionPool.get_adapter(connection)
        await adapter.connect()
        result = await adapter.delete_row(
            dto.table_name,
            dto.primary_keys,
            dto.schema,
        )

        return RowOperationResultDTO(
            success=result.get("success", False),
            affected_rows=result.get("affected_rows", 0),
            execution_time_ms=result.get("execution_time_ms", 0),
            has_error=result.get("has_error", False),
            error_message=result.get("error_message"),
        )
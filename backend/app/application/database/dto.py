from pydantic import BaseModel
from typing import Optional, List, Any, Dict


class QueryExecuteDTO(BaseModel):
    connection_id: int
    sql: str
    schema_name: Optional[str] = None
    limit: int = 1000
    timeout: float = 30.0


class TableDataRequestDTO(BaseModel):
    connection_id: int
    table_name: str
    schema: Optional[str] = None
    page: int = 1
    page_size: int = 100
    order_by: Optional[str] = None
    order_desc: bool = False


class QueryResultDTO(BaseModel):
    columns: List[str]
    rows: List[List[Any]]
    row_count: int
    returned_rows: int = 0
    truncated: bool = False
    execution_time_ms: int
    has_error: bool
    error_message: Optional[str] = None


class TableInfoDTO(BaseModel):
    name: str
    schema: str
    columns: List[dict]
    indexes: List[dict]
    row_count: Optional[int] = None


class SchemaListDTO(BaseModel):
    schemas: List[str]


class TableListDTO(BaseModel):
    tables: List[str]


class RowUpdateDTO(BaseModel):
    connection_id: int
    table_name: str
    schema: Optional[str] = None
    primary_keys: Dict[str, Any]
    new_values: Dict[str, Any]


class RowDeleteDTO(BaseModel):
    connection_id: int
    table_name: str
    schema: Optional[str] = None
    primary_keys: Dict[str, Any]


class RowOperationResultDTO(BaseModel):
    success: bool
    affected_rows: int
    execution_time_ms: int
    has_error: bool
    error_message: Optional[str] = None
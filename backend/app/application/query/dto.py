from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class QueryHistoryDTO(BaseModel):
    id: int
    connection_id: int
    sql: str
    executed_at: datetime
    execution_time_ms: Optional[int] = None
    rows_returned: Optional[int] = None
    has_error: bool
    error_message: Optional[str] = None


class QueryHistoryListDTO(BaseModel):
    items: List[QueryHistoryDTO]
    total: int
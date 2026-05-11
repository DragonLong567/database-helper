from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List

from app.domain.shared.base import Entity


@dataclass(kw_only=True)
class QueryHistory(Entity):
    connection_id: int
    sql: str
    executed_at: datetime = field(default_factory=datetime.now)
    execution_time_ms: Optional[int] = None
    rows_returned: Optional[int] = None
    has_error: bool = False
    error_message: Optional[str] = None
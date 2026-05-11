from dataclasses import dataclass, field
from typing import List, Optional, Any
from enum import Enum

from app.domain.shared.base import Entity, ValueObject


class ColumnType(Enum):
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    JSON = "json"
    BLOB = "blob"
    OTHER = "other"


@dataclass(frozen=True)
class Column(ValueObject):
    name: str
    data_type: ColumnType
    original_type: str
    is_nullable: bool
    is_primary_key: bool
    default_value: Optional[str] = None
    comment: Optional[str] = None


@dataclass(frozen=True)
class Index(ValueObject):
    name: str
    columns: List[str]
    is_unique: bool
    is_primary: bool


@dataclass(frozen=True)
class ForeignKey(ValueObject):
    name: str
    columns: List[str]
    ref_table: str
    ref_columns: List[str]


@dataclass(kw_only=True)
class Table(Entity):
    name: str
    schema: str
    columns: List[Column] = field(default_factory=list)
    indexes: List[Index] = field(default_factory=list)
    foreign_keys: List[ForeignKey] = field(default_factory=list)
    row_count: Optional[int] = None
    comment: Optional[str] = None


@dataclass(kw_only=True)
class TableData(Entity):
    table_id: str
    columns: List[str]
    rows: List[List[Any]]
    total_rows: int
    page: int
    page_size: int
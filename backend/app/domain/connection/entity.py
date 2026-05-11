from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from enum import Enum

from app.domain.shared.base import Entity, ValueObject


class DatabaseType(Enum):
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQLITE = "sqlite"
    MONGODB = "mongodb"
    REDIS = "redis"


@dataclass(frozen=True)
class ConnectionParams(ValueObject):
    host: str
    port: int
    username: str
    password: str
    database: str


@dataclass(kw_only=True)
class DatabaseConnection(Entity):
    name: str
    db_type: DatabaseType
    params: ConnectionParams
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def update_params(self, params: ConnectionParams) -> None:
        self.params = params
        self.updated_at = datetime.now()

    def deactivate(self) -> None:
        self.is_active = False
        self.updated_at = datetime.now()

    def activate(self) -> None:
        self.is_active = True
        self.updated_at = datetime.now()
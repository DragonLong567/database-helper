from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class ConnectionCreateDTO(BaseModel):
    name: str
    db_type: str
    host: str
    port: int
    username: str
    password: str
    database: str


class ConnectionUpdateDTO(BaseModel):
    name: Optional[str] = None
    host: Optional[str] = None
    port: Optional[int] = None
    username: Optional[str] = None
    password: Optional[str] = None
    database: Optional[str] = None
    is_active: Optional[bool] = None


class ConnectionResponseDTO(BaseModel):
    id: int
    name: str
    db_type: str
    host: str
    port: int
    username: str
    database: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class TestConnectionDTO(BaseModel):
    host: str
    port: int
    username: str
    password: str
    database: str
    db_type: str
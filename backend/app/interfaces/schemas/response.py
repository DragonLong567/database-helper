from __future__ import annotations
from typing import Generic, TypeVar, Optional, Any
from pydantic import BaseModel

T = TypeVar('T')


class ApiResponse(BaseModel, Generic[T]):
    code: int = 0
    msg: str = "success"
    data: Optional[T] = None

    @classmethod
    def success(cls, data: T = None, msg: str = "success") -> ApiResponse[T]:
        return cls(code=0, msg=msg, data=data)

    @classmethod
    def error(cls, msg: str, code: int = 1) -> ApiResponse[None]:
        return cls(code=code, msg=msg, data=None)
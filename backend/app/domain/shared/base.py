from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class Entity:
    """实体基类"""

    id: int | None = None

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, Entity):
            return False
        return self.id == other.id


class ValueObject:
    """值对象基类"""

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, self.__class__):
            return False
        return self.__dict__ == other.__dict__

    def __hash__(self) -> int:
        return hash(tuple(sorted(self.__dict__.items())))
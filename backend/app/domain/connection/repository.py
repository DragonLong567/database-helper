from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.connection.entity import DatabaseConnection


class ConnectionRepository(ABC):
    @abstractmethod
    async def save(self, connection: DatabaseConnection) -> DatabaseConnection:
        pass

    @abstractmethod
    async def find_by_id(self, id: int) -> Optional[DatabaseConnection]:
        pass

    @abstractmethod
    async def find_all(self) -> List[DatabaseConnection]:
        pass

    @abstractmethod
    async def delete(self, id: int) -> None:
        pass


class QueryHistoryRepository(ABC):
    @abstractmethod
    async def save(self, history) -> None:
        pass

    @abstractmethod
    async def find_by_connection(
        self, connection_id: int, limit: int = 50
    ) -> List:
        pass

    @abstractmethod
    async def delete(self, id: int) -> None:
        pass
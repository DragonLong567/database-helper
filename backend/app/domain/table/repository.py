from abc import ABC, abstractmethod
from typing import List, Optional, Any, Dict


class TableRepository(ABC):
    @abstractmethod
    async def get_tables(self, schema: Optional[str] = None) -> List[str]:
        pass

    @abstractmethod
    async def get_table_detail(self, table_name: str, schema: Optional[str] = None) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def get_table_data(
        self,
        table_name: str,
        schema: Optional[str] = None,
        page: int = 1,
        page_size: int = 100,
        order_by: Optional[str] = None,
        order_desc: bool = False,
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def execute_query(self, sql: str, schema: Optional[str] = None, limit: int = 1000, timeout: float = 30.0) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def get_schemas(self) -> List[str]:
        pass
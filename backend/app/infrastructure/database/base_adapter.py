from abc import ABC, abstractmethod
from typing import List, Optional, Any, Dict


class DatabaseAdapter(ABC):
    """数据库适配器基类"""

    @abstractmethod
    async def connect(self) -> bool:
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        pass

    @abstractmethod
    async def test_connection(self) -> bool:
        pass

    @abstractmethod
    async def get_schemas(self) -> List[str]:
        """获取数据库/schema列表"""
        pass

    @abstractmethod
    async def get_tables(self, schema: Optional[str] = None) -> List[str]:
        """获取表/key列表"""
        pass

    @abstractmethod
    async def get_table_detail(self, table_name: str, schema: Optional[str] = None) -> Dict[str, Any]:
        """获取表/key详情"""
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
        """获取表/key数据"""
        pass

    @abstractmethod
    async def execute_query(self, sql: str, schema: Optional[str] = None, limit: int = 1000, timeout: float = 30.0) -> Dict[str, Any]:
        """执行查询/命令"""
        pass

    @abstractmethod
    async def update_row(
        self,
        table_name: str,
        primary_keys: Dict[str, Any],
        new_values: Dict[str, Any],
        schema: Optional[str] = None,
    ) -> Dict[str, Any]:
        """更新单行数据"""
        pass

    @abstractmethod
    async def delete_row(
        self,
        table_name: str,
        primary_keys: Dict[str, Any],
        schema: Optional[str] = None,
    ) -> Dict[str, Any]:
        """删除单行数据"""
        pass


class KeyValueAdapter(DatabaseAdapter):
    """键值数据库适配器基类（Redis等）"""

    @abstractmethod
    async def get_key_types(self) -> List[str]:
        """获取支持的键类型"""
        pass

    @abstractmethod
    async def get_key_detail(self, key: str, db: Optional[int] = None) -> Dict[str, Any]:
        """获取键详细信息"""
        pass

    @abstractmethod
    async def get_key_value(self, key: str, db: Optional[int] = None) -> Any:
        """获取键值"""
        pass

    @abstractmethod
    async def scan_keys(self, pattern: str = "*", db: Optional[int] = None, count: int = 100) -> List[str]:
        """扫描键"""
        pass

    @abstractmethod
    async def execute_command(self, command: str, *args) -> Any:
        """执行原始命令"""
        pass
from typing import List, Optional, Any, Dict
import asyncio
import time
import logging
import re

import aiomysql

from app.infrastructure.database.base_adapter import DatabaseAdapter

logger = logging.getLogger(__name__)


def validate_identifier(identifier: str) -> str:
    """验证 SQL 标识符（表名、列名）防止注入"""
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', identifier):
        raise ValueError(f"Invalid identifier: {identifier}")
    return identifier


class MySQLAdapter(DatabaseAdapter):
    """MySQL 数据库适配器"""

    def __init__(self, host: str, port: int, username: str, password: str, database: str):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.database = database
        self._pool: Optional[aiomysql.Pool] = None

    async def connect(self) -> bool:
        try:
            self._pool = await aiomysql.create_pool(
                host=self.host,
                port=self.port,
                user=self.username,
                password=self.password,
                db=self.database,
                minsize=1,
                maxsize=10,
                autocommit=True,
                charset='utf8mb4',
            )
            return True
        except Exception as e:
            logger.error(f"MySQL connection failed: {e}")
            return False

    async def disconnect(self) -> None:
        if self._pool:
            self._pool.close()
            await self._pool.wait_closed()
            self._pool = None

    async def test_connection(self) -> bool:
        try:
            conn = await aiomysql.connect(
                host=self.host,
                port=self.port,
                user=self.username,
                password=self.password,
                db=self.database,
                charset='utf8mb4',
            )
            await conn.ensure_closed()
            return True
        except Exception as e:
            logger.warning(f"MySQL test connection failed: {e}")
            return False

    async def get_schemas(self) -> List[str]:
        """获取数据库列表（MySQL 中 database 相当于 schema）"""
        if not self._pool:
            await self.connect()
        try:
            async with self._pool.acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute("SHOW DATABASES")
                    rows = await cur.fetchall()
                    # 过滤系统数据库
                    system_dbs = ('information_schema', 'mysql', 'performance_schema', 'sys')
                    return [row[0] for row in rows if row[0] not in system_dbs]
        except Exception as e:
            logger.error(f"Get schemas failed: {e}")
            return [self.database]

    async def get_tables(self, schema: Optional[str] = None) -> List[str]:
        """获取表列表"""
        if not self._pool:
            await self.connect()
        try:
            target_db = schema or self.database
            # SHOW TABLES 不支持参数化，需要直接拼接（标识符已验证）
            if schema:
                validate_identifier(schema)
            async with self._pool.acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute(f"SHOW TABLES FROM `{target_db}`")
                    rows = await cur.fetchall()
                    return [row[0] for row in rows]
        except Exception as e:
            logger.error(f"Get tables failed: {e}")
            return []

    async def get_table_detail(self, table_name: str, schema: Optional[str] = None) -> Dict[str, Any]:
        """获取表详情"""
        validate_identifier(table_name)
        if schema:
            validate_identifier(schema)

        if not self._pool:
            await self.connect()
        start_time = time.time()
        try:
            async with self._pool.acquire() as conn:
                async with conn.cursor() as cur:
                    target_db = schema or self.database

                    # 获取列信息
                    await cur.execute(
                        """
                        SELECT column_name, data_type, is_nullable, column_default,
                               character_maximum_length, numeric_precision, numeric_scale, ordinal_position
                        FROM information_schema.columns
                        WHERE table_schema = %s AND table_name = %s
                        ORDER BY ordinal_position
                        """,
                        (target_db, table_name)
                    )
                    columns_rows = await cur.fetchall()

                    # 获取主键 (使用 SHOW INDEX 查询 PRIMARY KEY)
                    await cur.execute(f"SHOW INDEX FROM `{target_db}`.`{table_name}` WHERE Key_name = 'PRIMARY'")
                    pk_rows = await cur.fetchall()
                    pk_columns = [row[4] for row in pk_rows]  # Column_name 在第5列 (索引4)

                    columns = []
                    for row in columns_rows:
                        original_type = row[1]
                        if row[4]:  # character_maximum_length
                            original_type = f"{original_type}({row[4]})"
                        elif row[5] and row[6]:  # numeric_precision, numeric_scale
                            original_type = f"{original_type}({row[5]},{row[6]})"
                        elif row[5]:  # numeric_precision
                            original_type = f"{original_type}({row[5]})"

                        is_pk = row[0] in pk_columns
                        columns.append({
                            "name": row[0],
                            "type": original_type,
                            "nullable": row[2] == "YES",
                            "primary_key": is_pk,
                            "default": row[3],
                        })

                    # 获取索引 (SHOW INDEX 不支持参数化)
                    await cur.execute(f"SHOW INDEX FROM `{target_db}`.`{table_name}`")
                    index_rows = await cur.fetchall()

                    indexes_dict: Dict[str, dict] = {}
                    for row in index_rows:
                        idx_name = row[2]  # Key_name
                        if idx_name not in indexes_dict:
                            indexes_dict[idx_name] = {
                                "name": idx_name,
                                "columns": [],
                                "unique": row[1] == 0,  # Non_unique (0=unique)
                                "primary": idx_name == "PRIMARY",
                            }
                        indexes_dict[idx_name]["columns"].append(row[4])  # Column_name

                    # 获取行数
                    await cur.execute(f"SELECT COUNT(*) FROM `{target_db}`.`{table_name}`")
                    count_row = await cur.fetchone()
                    row_count = count_row[0] if count_row else 0

                    execution_time = int((time.time() - start_time) * 1000)

                    return {
                        "name": table_name,
                        "schema": target_db,
                        "columns": columns,
                        "indexes": list(indexes_dict.values()),
                        "row_count": row_count,
                        "execution_time_ms": execution_time,
                        "has_error": False,
                        "error_message": None,
                    }
        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            logger.error(f"Get table detail failed: {e}")
            return {
                "name": table_name,
                "schema": schema or self.database,
                "columns": [],
                "indexes": [],
                "row_count": 0,
                "execution_time_ms": execution_time,
                "has_error": True,
                "error_message": str(e),
            }

    async def get_table_data(
        self,
        table_name: str,
        schema: Optional[str] = None,
        page: int = 1,
        page_size: int = 100,
        order_by: Optional[str] = None,
        order_desc: bool = False,
    ) -> Dict[str, Any]:
        """获取表数据"""
        validate_identifier(table_name)
        if schema:
            validate_identifier(schema)
        if order_by:
            validate_identifier(order_by)

        if not self._pool:
            await self.connect()
        start_time = time.time()
        try:
            async with self._pool.acquire() as conn:
                async with conn.cursor() as cur:
                    target_db = schema or self.database

                    offset = (page - 1) * page_size
                    order_clause = ""
                    if order_by:
                        direction = "DESC" if order_desc else "ASC"
                        order_clause = f"ORDER BY `{order_by}` {direction}"

                    query = f"SELECT * FROM `{target_db}`.`{table_name}` {order_clause} LIMIT {page_size} OFFSET {offset}"
                    await cur.execute(query)
                    rows = await cur.fetchall()
                    columns = [desc[0] for desc in cur.description]

                    # 获取总数
                    await cur.execute(f"SELECT COUNT(*) FROM `{target_db}`.`{table_name}`")
                    count_row = await cur.fetchone()
                    total_rows = count_row[0] if count_row else 0

                    data_rows = [[row[i] for i in range(len(columns))] for row in rows]
                    execution_time = int((time.time() - start_time) * 1000)

                    return {
                        "columns": columns,
                        "rows": data_rows,
                        "row_count": total_rows,
                        "returned_rows": len(data_rows),
                        "truncated": len(data_rows) < total_rows,
                        "execution_time_ms": execution_time,
                        "has_error": False,
                        "error_message": None,
                    }
        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            logger.error(f"Get table data failed: {e}")
            return {
                "columns": [],
                "rows": [],
                "row_count": 0,
                "returned_rows": 0,
                "truncated": False,
                "execution_time_ms": execution_time,
                "has_error": True,
                "error_message": str(e),
            }

    async def execute_query(self, sql: str, schema: Optional[str] = None, limit: int = 1000, timeout: float = 30.0) -> Dict[str, Any]:
        """执行 SQL 查询"""
        if not self._pool:
            await self.connect()
        start_time = time.time()
        try:
            async with self._pool.acquire() as conn:
                async with conn.cursor() as cur:
                    if schema and schema != self.database:
                        await cur.execute(f"USE `{schema}`")

                    # 使用 asyncio.wait_for 添加超时限制
                    await asyncio.wait_for(cur.execute(sql), timeout=timeout)
                    rows = await cur.fetchall()
                    columns = [desc[0] for desc in cur.description] if cur.description else []

                    actual_row_count = len(rows)
                    truncated = False

                    if len(rows) > limit:
                        rows = rows[:limit]
                        truncated = True
                        logger.warning(f"Query result truncated from {actual_row_count} to {limit} rows")

                    execution_time = int((time.time() - start_time) * 1000)

                    data_rows = [[row[i] for i in range(len(columns))] for row in rows] if columns else []

                    return {
                        "columns": columns,
                        "rows": data_rows,
                        "row_count": actual_row_count,
                        "returned_rows": len(rows),
                        "truncated": truncated,
                        "execution_time_ms": execution_time,
                        "has_error": False,
                        "error_message": None,
                    }
        except asyncio.TimeoutError:
            execution_time = int((time.time() - start_time) * 1000)
            logger.error(f"Query timeout after {timeout}s: {sql[:100]}...")
            return {
                "columns": [],
                "rows": [],
                "row_count": 0,
                "returned_rows": 0,
                "truncated": False,
                "execution_time_ms": execution_time,
                "has_error": True,
                "error_message": f"查询超时，超过 {timeout} 秒。请优化查询或添加 LIMIT 限制",
            }
        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            logger.error(f"Query execution error: {e}")
            return {
                "columns": [],
                "rows": [],
                "row_count": 0,
                "returned_rows": 0,
                "truncated": False,
                "execution_time_ms": execution_time,
                "has_error": True,
                "error_message": str(e),
            }

    async def update_row(
        self,
        table_name: str,
        primary_keys: Dict[str, Any],
        new_values: Dict[str, Any],
        schema: Optional[str] = None,
    ) -> Dict[str, Any]:
        """更新单行数据"""
        validate_identifier(table_name)
        if schema:
            validate_identifier(schema)
        for col in primary_keys.keys():
            validate_identifier(col)
        for col in new_values.keys():
            validate_identifier(col)

        if not self._pool:
            await self.connect()
        start_time = time.time()
        try:
            async with self._pool.acquire() as conn:
                async with conn.cursor() as cur:
                    target_db = schema or self.database

                    # 构建 SET 子句 (MySQL 使用 %s 占位符)
                    set_parts = [f"`{col}` = %s" for col in new_values.keys()]
                    set_values = list(new_values.values())

                    # 构建 WHERE 子句
                    where_parts = [f"`{col}` = %s" for col in primary_keys.keys()]
                    where_values = list(primary_keys.values())

                    all_values = tuple(set_values + where_values)
                    sql = f"UPDATE `{target_db}`.`{table_name}` SET {', '.join(set_parts)} WHERE {' AND '.join(where_parts)}"

                    await cur.execute(sql, all_values)
                    affected_rows = cur.rowcount

                    execution_time = int((time.time() - start_time) * 1000)
                    return {
                        "success": True,
                        "affected_rows": affected_rows,
                        "execution_time_ms": execution_time,
                        "has_error": False,
                        "error_message": None,
                    }
        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            logger.error(f"Update row failed: {e}")
            return {
                "success": False,
                "affected_rows": 0,
                "execution_time_ms": execution_time,
                "has_error": True,
                "error_message": str(e),
            }

    async def delete_row(
        self,
        table_name: str,
        primary_keys: Dict[str, Any],
        schema: Optional[str] = None,
    ) -> Dict[str, Any]:
        """删除单行数据"""
        validate_identifier(table_name)
        if schema:
            validate_identifier(schema)
        for col in primary_keys.keys():
            validate_identifier(col)

        if not self._pool:
            await self.connect()
        start_time = time.time()
        try:
            async with self._pool.acquire() as conn:
                async with conn.cursor() as cur:
                    target_db = schema or self.database

                    # 构建 WHERE 子句
                    where_parts = [f"`{col}` = %s" for col in primary_keys.keys()]
                    where_values = tuple(primary_keys.values())

                    sql = f"DELETE FROM `{target_db}`.`{table_name}` WHERE {' AND '.join(where_parts)}"

                    await cur.execute(sql, where_values)
                    affected_rows = cur.rowcount

                    execution_time = int((time.time() - start_time) * 1000)
                    return {
                        "success": True,
                        "affected_rows": affected_rows,
                        "execution_time_ms": execution_time,
                        "has_error": False,
                        "error_message": None,
                    }
        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            logger.error(f"Delete row failed: {e}")
            return {
                "success": False,
                "affected_rows": 0,
                "execution_time_ms": execution_time,
                "has_error": True,
                "error_message": str(e),
            }
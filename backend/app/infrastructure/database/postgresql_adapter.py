from typing import List, Optional, Any, Dict
import asyncpg
import asyncio
import time
import logging
import re

from app.infrastructure.database.base_adapter import DatabaseAdapter
from app.domain.table.repository import TableRepository

logger = logging.getLogger(__name__)


def validate_identifier(identifier: str) -> str:
    """验证 SQL 标识符（表名、schema名、列名）防止注入"""
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', identifier):
        raise ValueError(f"Invalid identifier: {identifier}")
    return identifier


class PostgreSQLAdapter(DatabaseAdapter, TableRepository):
    def __init__(self, host: str, port: int, username: str, password: str, database: str):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.database = database
        self._pool: Optional[asyncpg.Pool] = None

    async def connect(self) -> bool:
        try:
            self._pool = await asyncpg.create_pool(
                host=self.host,
                port=self.port,
                user=self.username,
                password=self.password,
                database=self.database,
                min_size=1,
                max_size=10,
                command_timeout=60,
            )
            return True
        except Exception as e:
            logger.error(f"Connection failed: {e}")
            return False

    async def disconnect(self) -> None:
        if self._pool:
            await self._pool.close()
            self._pool = None

    async def test_connection(self) -> bool:
        try:
            conn = await asyncpg.connect(
                host=self.host,
                port=self.port,
                user=self.username,
                password=self.password,
                database=self.database,
            )
            await conn.close()
            return True
        except Exception as e:
            logger.warning(f"Test connection failed: {e}")
            return False

    async def get_schemas(self) -> List[str]:
        if not self._pool:
            await self.connect()
        try:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    "SELECT schema_name FROM information_schema.schemata "
                    "WHERE schema_name NOT IN ('pg_catalog', 'information_schema', 'pg_toast') "
                    "ORDER BY schema_name"
                )
                return [row["schema_name"] for row in rows]
        except Exception as e:
            logger.error(f"Get schemas failed: {e}")
            return []

    async def get_tables(self, schema: Optional[str] = None) -> List[str]:
        if not self._pool:
            await self.connect()
        try:
            async with self._pool.acquire() as conn:
                if schema:
                    rows = await conn.fetch(
                        "SELECT table_name FROM information_schema.tables "
                        "WHERE table_schema = $1 AND table_type = 'BASE TABLE' "
                        "ORDER BY table_name",
                        schema,
                    )
                else:
                    rows = await conn.fetch(
                        "SELECT table_schema, table_name FROM information_schema.tables "
                        "WHERE table_schema NOT IN ('pg_catalog', 'information_schema') "
                        "AND table_type = 'BASE TABLE' "
                        "ORDER BY table_schema, table_name"
                    )
                if schema:
                    return [row["table_name"] for row in rows]
                return [f"{row['table_schema']}.{row['table_name']}" for row in rows]
        except Exception as e:
            logger.error(f"Get tables failed: {e}")
            return []

    async def get_table_detail(self, table_name: str, schema: Optional[str] = None) -> Dict[str, Any]:
        validate_identifier(table_name)
        if schema:
            validate_identifier(schema)

        if not self._pool:
            await self.connect()
        start_time = time.time()
        try:
            async with self._pool.acquire() as conn:
                actual_schema = schema or "public"

                columns_query = """
                    SELECT
                        column_name,
                        data_type,
                        is_nullable,
                        column_default,
                        character_maximum_length,
                        numeric_precision,
                        numeric_scale,
                        ordinal_position
                    FROM information_schema.columns
                    WHERE table_schema = $1 AND table_name = $2
                    ORDER BY ordinal_position
                """
                columns_rows = await conn.fetch(columns_query, actual_schema, table_name)

                pk_query = """
                    SELECT kcu.column_name
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.key_column_usage kcu
                        ON tc.constraint_name = kcu.constraint_name
                        AND tc.table_schema = kcu.table_schema
                    WHERE tc.constraint_type = 'PRIMARY KEY'
                        AND tc.table_schema = $1
                        AND tc.table_name = $2
                    ORDER BY kcu.ordinal_position
                """
                pk_rows = await conn.fetch(pk_query, actual_schema, table_name)
                pk_columns = [row["column_name"] for row in pk_rows]

                columns = []
                for row in columns_rows:
                    original_type = row["data_type"]
                    if row["character_maximum_length"]:
                        original_type = f"{original_type}({row['character_maximum_length']})"
                    elif row["numeric_precision"] and row["numeric_scale"]:
                        original_type = f"{original_type}({row['numeric_precision']},{row['numeric_scale']})"
                    elif row["numeric_precision"]:
                        original_type = f"{original_type}({row['numeric_precision']})"

                    is_pk = row["column_name"] in pk_columns
                    columns.append({
                        "name": row["column_name"],
                        "type": original_type,
                        "nullable": row["is_nullable"] == "YES",
                        "primary_key": is_pk,
                        "default": row["column_default"],
                    })

                indexes_query = """
                    SELECT
                        i.relname as index_name,
                        a.attname as column_name,
                        ix.indisunique as is_unique,
                        ix.indisprimary as is_primary
                    FROM pg_class t
                    JOIN pg_index ix ON t.oid = ix.indrelid
                    JOIN pg_class i ON i.oid = ix.indexrelid
                    JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = ANY(ix.indkey)
                    JOIN pg_namespace n ON n.oid = t.relnamespace
                    WHERE n.nspname = $1 AND t.relname = $2
                    ORDER BY i.relname, a.attnum
                """
                index_rows = await conn.fetch(indexes_query, actual_schema, table_name)

                indexes_dict: Dict[str, dict] = {}
                for row in index_rows:
                    idx_name = row["index_name"]
                    if idx_name not in indexes_dict:
                        indexes_dict[idx_name] = {
                            "name": idx_name,
                            "columns": [],
                            "unique": row["is_unique"],
                            "primary": row["is_primary"],
                        }
                    indexes_dict[idx_name]["columns"].append(row["column_name"])

                count_query = f"SELECT COUNT(*) as count FROM {actual_schema}.{table_name}"
                count_row = await conn.fetchrow(count_query)
                row_count = count_row["count"]

                execution_time = int((time.time() - start_time) * 1000)

                return {
                    "name": table_name,
                    "schema": actual_schema,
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
                "schema": schema or "public",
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
                actual_schema = schema or "public"

                offset = (page - 1) * page_size
                order_clause = ""
                if order_by:
                    direction = "DESC" if order_desc else "ASC"
                    order_clause = f"ORDER BY {order_by} {direction}"

                query = f"""
                    SELECT * FROM {actual_schema}.{table_name}
                    {order_clause}
                    LIMIT {page_size} OFFSET {offset}
                """
                rows = await conn.fetch(query)

                count_query = f"SELECT COUNT(*) as count FROM {actual_schema}.{table_name}"
                count_row = await conn.fetchrow(count_query)
                total_rows = count_row["count"]

                columns = list(rows[0].keys()) if rows else []
                data_rows = [[row[col] for col in columns] for row in rows]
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
        if not self._pool:
            await self.connect()
        async with self._pool.acquire() as conn:
            start_time = time.time()
            try:
                if schema:
                    validate_identifier(schema)
                    await conn.execute(f"SET search_path TO {schema}")

                # 使用 asyncio.wait_for 添加超时限制
                rows = await asyncio.wait_for(conn.fetch(sql), timeout=timeout)

                # 记录实际总数
                actual_row_count = len(rows)
                truncated = False

                # 限制返回行数，防止大数据量
                if len(rows) > limit:
                    rows = rows[:limit]
                    truncated = True
                    logger.warning(f"Query result truncated from {actual_row_count} to {limit} rows")

                execution_time = int((time.time() - start_time) * 1000)

                columns = list(rows[0].keys()) if rows else []
                # 显式按列名映射，避免顺序依赖
                data_rows = [[row[col] for col in columns] for row in rows]

                return {
                    "columns": columns,
                    "rows": data_rows,
                    "row_count": actual_row_count,  # 返回实际总数
                    "returned_rows": len(rows),     # 返回实际返回的行数
                    "truncated": truncated,        # 标记是否截断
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
                actual_schema = schema or "public"

                # 构建 SET 子句
                set_parts = []
                set_values = []
                for i, (col, val) in enumerate(new_values.items()):
                    set_parts.append(f"{col} = ${i + 1}")
                    set_values.append(val)

                # 构建 WHERE 子句
                where_parts = []
                where_values = []
                for i, (col, val) in enumerate(primary_keys.items()):
                    where_parts.append(f"{col} = ${len(new_values) + i + 1}")
                    where_values.append(val)

                all_values = set_values + where_values
                sql = f"UPDATE {actual_schema}.{table_name} SET {', '.join(set_parts)} WHERE {' AND '.join(where_parts)}"

                result = await conn.execute(sql, *all_values)
                # 解析 "UPDATE N" 格式
                try:
                    affected_rows = int(result.split()[-1])
                except (ValueError, IndexError):
                    affected_rows = 0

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
                actual_schema = schema or "public"

                # 构建 WHERE 子句
                where_parts = []
                where_values = []
                for i, (col, val) in enumerate(primary_keys.items()):
                    where_parts.append(f"{col} = ${i + 1}")
                    where_values.append(val)

                sql = f"DELETE FROM {actual_schema}.{table_name} WHERE {' AND '.join(where_parts)}"
                result = await conn.execute(sql, *where_values)
                # 解析 "DELETE N" 格式
                try:
                    affected_rows = int(result.split()[-1])
                except (ValueError, IndexError):
                    affected_rows = 0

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

    
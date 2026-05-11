import asyncio
import time
import logging
from typing import List, Optional, Any, Dict

import redis.asyncio as redis

from app.infrastructure.database.base_adapter import KeyValueAdapter
from app.infrastructure.exceptions import BusinessException

logger = logging.getLogger(__name__)


def validate_key(key: str) -> str:
    """验证 Redis key 防止注入"""
    # Redis key 可以包含空格和特殊字符，但需要限制危险字符
    if not key or len(key) > 1024:
        raise ValueError(f"Invalid key: {key}")
    return key


class RedisAdapter(KeyValueAdapter):
    """Redis 数据库适配器"""

    def __init__(self, host: str, port: int, password: str, db: int = 0):
        self.host = host
        self.port = port
        self.password = password if password else None
        self.db = db
        self._client: Optional[redis.Redis] = None
        self._connected = False

    async def connect(self) -> bool:
        try:
            self._client = redis.Redis(
                host=self.host,
                port=self.port,
                password=self.password,
                db=self.db,
                decode_responses=True,
                socket_timeout=5,
                socket_connect_timeout=5,
            )
            # 测试连接
            await self._client.ping()
            self._connected = True
            return True
        except Exception as e:
            logger.error(f"Redis connection failed: {e}")
            return False

    async def disconnect(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None
            self._connected = False

    async def test_connection(self) -> bool:
        try:
            client = redis.Redis(
                host=self.host,
                port=self.port,
                password=self.password,
                db=self.db,
                decode_responses=True,
                socket_timeout=5,
                socket_connect_timeout=5,
            )
            await client.ping()
            await client.aclose()
            return True
        except Exception as e:
            logger.error(f"Redis test connection failed: {e}")
            return False

    async def _ensure_connected(self) -> None:
        if not self._client or not self._connected:
            success = await self.connect()
            if not success:
                raise BusinessException(msg="Redis 连接失败")

    async def get_schemas(self) -> List[str]:
        """获取 Redis databases (0-15)"""
        await self._ensure_connected()
        try:
            # 获取所有数据库信息
            info = await self._client.info("keyspace")
            databases = []

            # Redis 默认有 16 个数据库 (0-15)
            for db_num in range(16):
                db_key = f"db{db_num}"
                if db_key in info:
                    databases.append(str(db_num))
                elif db_num == 0:
                    # db0 可能没有数据但仍然存在
                    databases.append("0")

            return databases if databases else ["0"]
        except Exception as e:
            logger.error(f"Get databases failed: {e}")
            return ["0"]

    async def get_tables(self, schema: Optional[str] = None) -> List[str]:
        """获取 Redis keys"""
        await self._ensure_connected()
        original_db = self.db
        target_db = int(schema) if schema else self.db
        try:
            # 切换到指定数据库
            if target_db != self.db:
                await self._client.select(target_db)

            # 使用 SCAN 命令获取 keys，避免阻塞
            keys = []
            cursor = 0
            scan_count = 1000

            while True:
                cursor, batch = await self._client.scan(cursor=cursor, count=scan_count, match="*")
                keys.extend(batch)
                if cursor == 0 or len(keys) >= 5000:
                    break

            return keys[:5000]  # 限制最多返回5000个key
        except Exception as e:
            logger.error(f"Get keys failed: {e}")
            return []
        finally:
            # 恢复原数据库
            if target_db != original_db:
                await self._client.select(original_db)

    async def get_table_detail(self, table_name: str, schema: Optional[str] = None) -> Dict[str, Any]:
        """获取 key 详情"""
        return await self.get_key_detail(table_name, schema)

    async def get_table_data(
        self,
        table_name: str,
        schema: Optional[str] = None,
        page: int = 1,
        page_size: int = 100,
        order_by: Optional[str] = None,
        order_desc: bool = False,
    ) -> Dict[str, Any]:
        """获取 key 数据"""
        await self._ensure_connected()
        start_time = time.time()
        original_db = self.db
        target_db = int(schema) if schema else self.db
        try:
            if target_db != self.db:
                await self._client.select(target_db)

            key = validate_key(table_name)
            key_type = await self._client.type(key)

            execution_time = int((time.time() - start_time) * 1000)

            if key_type == "none":
                return {
                    "columns": ["key", "type", "value"],
                    "rows": [[key, "none", "Key does not exist"]],
                    "row_count": 1,
                    "returned_rows": 1,
                    "truncated": False,
                    "execution_time_ms": execution_time,
                    "has_error": False,
                    "error_message": None,
                }

            value = await self._get_key_value(key, key_type)

            return {
                "columns": ["key", "type", "value"],
                "rows": [[key, key_type, value]],
                "row_count": 1,
                "returned_rows": 1,
                "truncated": False,
                "execution_time_ms": execution_time,
                "has_error": False,
                "error_message": None,
            }
        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            logger.error(f"Get key data failed: {e}")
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
        finally:
            if target_db != original_db:
                await self._client.select(original_db)

    async def execute_query(self, sql: str, schema: Optional[str] = None, limit: int = 1000, timeout: float = 30.0) -> Dict[str, Any]:
        """执行 Redis 命令"""
        await self._ensure_connected()
        start_time = time.time()
        original_db = self.db
        target_db = int(schema) if schema else self.db

        try:
            if target_db != self.db:
                await self._client.select(target_db)

            # 解析命令
            parts = sql.strip().split()
            if not parts:
                raise ValueError("Empty command")

            command = parts[0].upper()
            args = parts[1:] if len(parts) > 1 else []

            # 执行命令
            result = await asyncio.wait_for(
                self._client.execute_command(command, *args),
                timeout=timeout
            )

            execution_time = int((time.time() - start_time) * 1000)

            # 格式化结果
            if isinstance(result, (list, tuple)):
                rows = [[item] for item in result[:limit]]
                truncated = len(result) > limit
                actual_count = len(result)
            elif isinstance(result, dict):
                rows = [[k, v] for k, v in result.items()][:limit]
                truncated = len(result) > limit
                actual_count = len(result)
            else:
                rows = [[result]]
                actual_count = 1
                truncated = False

            columns = ["result"] if not isinstance(result, dict) else ["key", "value"]

            return {
                "columns": columns,
                "rows": rows,
                "row_count": actual_count,
                "returned_rows": len(rows),
                "truncated": truncated,
                "execution_time_ms": execution_time,
                "has_error": False,
                "error_message": None,
            }
        except asyncio.TimeoutError:
            execution_time = int((time.time() - start_time) * 1000)
            return {
                "columns": [],
                "rows": [],
                "row_count": 0,
                "returned_rows": 0,
                "truncated": False,
                "execution_time_ms": execution_time,
                "has_error": True,
                "error_message": f"命令超时，超过 {timeout} 秒",
            }
        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            logger.error(f"Execute command failed: {e}")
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
        finally:
            if target_db != original_db:
                await self._client.select(original_db)

    async def get_key_types(self) -> List[str]:
        """获取支持的键类型"""
        return ["string", "list", "set", "hash", "zset", "stream", "none"]

    async def get_key_detail(self, key: str, db: Optional[int] = None) -> Dict[str, Any]:
        """获取键详细信息"""
        await self._ensure_connected()
        original_db = self.db
        target_db = int(db) if db else self.db
        try:
            if target_db != self.db:
                await self._client.select(target_db)

            key = validate_key(key)

            key_type = await self._client.type(key)
            ttl = await self._client.ttl(key)
            encoding = await self._client.object("encoding", key) if key_type != "none" else None

            info = {
                "name": key,
                "schema": str(target_db),
                "type": key_type,
                "ttl": ttl if ttl > 0 else "无过期时间",
                "encoding": encoding,
                "size": 0,
                "columns": [],
                "has_error": False,
                "error_message": None,
            }

            # 获取大小和内容预览
            if key_type == "string":
                info["size"] = await self._client.strlen(key)
                value = await self._client.get(key)
                info["preview"] = value[:200] if value and len(value) > 200 else value
                info["columns"] = [{"name": "value", "type": "string"}]
            elif key_type == "list":
                info["size"] = await self._client.llen(key)
                info["preview"] = await self._client.lrange(key, 0, 4)
                info["columns"] = [{"name": "index", "type": "integer"}, {"name": "value", "type": "string"}]
            elif key_type == "set":
                info["size"] = await self._client.scard(key)
                info["preview"] = list(await self._client.smembers(key))[:5]
                info["columns"] = [{"name": "member", "type": "string"}]
            elif key_type == "zset":
                info["size"] = await self._client.zcard(key)
                info["preview"] = await self._client.zrange(key, 0, 4, withscores=True)
                info["columns"] = [{"name": "member", "type": "string"}, {"name": "score", "type": "float"}]
            elif key_type == "hash":
                info["size"] = await self._client.hlen(key)
                info["preview"] = dict(list((await self._client.hgetall(key)).items())[:5])
                info["columns"] = [{"name": "field", "type": "string"}, {"name": "value", "type": "string"}]
            elif key_type == "none":
                info["size"] = 0
                info["preview"] = "Key does not exist"

            return info
        except Exception as e:
            logger.error(f"Get key detail failed: {e}")
            return {
                "name": key,
                "schema": str(target_db),
                "type": "none",
                "ttl": "无过期时间",
                "encoding": None,
                "size": 0,
                "columns": [],
                "preview": None,
                "has_error": True,
                "error_message": str(e),
            }
        finally:
            if target_db != original_db:
                await self._client.select(original_db)

    async def get_key_value(self, key: str, db: Optional[int] = None) -> Any:
        """获取键值"""
        await self._ensure_connected()
        original_db = self.db
        target_db = int(db) if db else self.db
        try:
            if target_db != self.db:
                await self._client.select(target_db)

            key_type = await self._client.type(key)
            return await self._get_key_value(key, key_type)
        finally:
            if target_db != original_db:
                await self._client.select(original_db)

    async def _get_key_value(self, key: str, key_type: str) -> Any:
        """根据类型获取键值"""
        if key_type == "string":
            return await self._client.get(key)
        elif key_type == "list":
            return await self._client.lrange(key, 0, -1)
        elif key_type == "set":
            return list(await self._client.smembers(key))
        elif key_type == "zset":
            return await self._client.zrange(key, 0, -1, withscores=True)
        elif key_type == "hash":
            return await self._client.hgetall(key)
        elif key_type == "stream":
            return await self._client.xrange(key, "-", "+", count=100)
        else:
            return None

    async def scan_keys(self, pattern: str = "*", db: Optional[int] = None, count: int = 100) -> List[str]:
        """扫描键"""
        await self._ensure_connected()
        original_db = self.db
        target_db = int(db) if db else self.db
        try:
            if target_db != self.db:
                await self._client.select(target_db)

            keys = []
            cursor = 0

            while True:
                cursor, batch = await self._client.scan(cursor=cursor, match=pattern, count=count)
                keys.extend(batch)
                if cursor == 0 or len(keys) >= count:
                    break

            return keys[:count]
        except Exception as e:
            logger.error(f"Scan keys failed: {e}")
            return []
        finally:
            if target_db != original_db:
                await self._client.select(original_db)

    async def execute_command(self, command: str, *args) -> Any:
        """执行原始命令（不涉及数据库切换）"""
        await self._ensure_connected()
        return await self._client.execute_command(command, *args)

    async def get_db_size(self, db: Optional[int] = None) -> int:
        """获取数据库大小"""
        await self._ensure_connected()
        original_db = self.db
        target_db = int(db) if db else self.db
        try:
            if target_db != self.db:
                await self._client.select(target_db)
            return await self._client.dbsize()
        finally:
            if target_db != original_db:
                await self._client.select(original_db)

    async def get_info(self, section: str = "default") -> Dict[str, Any]:
        """获取 Redis 信息"""
        await self._ensure_connected()
        return await self._client.info(section)

    async def update_row(
        self,
        table_name: str,
        primary_keys: Dict[str, Any],
        new_values: Dict[str, Any],
        schema: Optional[str] = None,
    ) -> Dict[str, Any]:
        """更新 Redis key 数据"""
        await self._ensure_connected()
        start_time = time.time()
        original_db = self.db
        target_db = int(schema) if schema else self.db
        try:
            if target_db != self.db:
                await self._client.select(target_db)

            key = validate_key(table_name)
            key_type = await self._client.type(key)

            # key 不存在时返回错误
            if key_type == "none":
                execution_time = int((time.time() - start_time) * 1000)
                return {
                    "success": False,
                    "affected_rows": 0,
                    "execution_time_ms": execution_time,
                    "has_error": True,
                    "error_message": "Key does not exist",
                }

            # 根据 key 类型更新
            if key_type == "string":
                # new_values 应包含 "value" 字段
                new_value = new_values.get("value", "")
                await self._client.set(key, new_value)
                affected_rows = 1
            elif key_type == "hash":
                # new_values 可能包含多个 field-value
                if new_values:
                    await self._client.hset(key, mapping=new_values)
                    affected_rows = len(new_values)
                else:
                    affected_rows = 0
            elif key_type == "list":
                # new_values 应包含 "index" 和 "value"
                index = new_values.get("index", 0)
                value = new_values.get("value", "")
                await self._client.lset(key, int(index), value)
                affected_rows = 1
            elif key_type == "set":
                # new_values 应包含新成员
                if "member" in new_values:
                    old_member = primary_keys.get("member", "")
                    if old_member:
                        await self._client.srem(key, old_member)
                    await self._client.sadd(key, new_values["member"])
                    affected_rows = 1
                else:
                    affected_rows = 0
            elif key_type == "zset":
                # new_values 应包含 "score" 和 "member"
                score = new_values.get("score", 0)
                member = new_values.get("member", "")
                if member:
                    await self._client.zadd(key, {member: float(score)})
                    affected_rows = 1
                else:
                    affected_rows = 0
            else:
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
            logger.error(f"Update key failed: {e}")
            return {
                "success": False,
                "affected_rows": 0,
                "execution_time_ms": execution_time,
                "has_error": True,
                "error_message": str(e),
            }
        finally:
            if target_db != original_db:
                await self._client.select(original_db)

    async def delete_row(
        self,
        table_name: str,
        primary_keys: Dict[str, Any],
        schema: Optional[str] = None,
    ) -> Dict[str, Any]:
        """删除 Redis key"""
        await self._ensure_connected()
        start_time = time.time()
        original_db = self.db
        target_db = int(schema) if schema else self.db
        try:
            if target_db != self.db:
                await self._client.select(target_db)

            key = validate_key(table_name)
            affected_rows = await self._client.delete(key)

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
            logger.error(f"Delete key failed: {e}")
            return {
                "success": False,
                "affected_rows": 0,
                "execution_time_ms": execution_time,
                "has_error": True,
                "error_message": str(e),
            }
        finally:
            if target_db != original_db:
                await self._client.select(original_db)
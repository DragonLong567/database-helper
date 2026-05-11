# Database Helper

一个强大的多数据库可视化工具，采用 DDD（领域驱动设计）架构，支持 PostgreSQL、MySQL 等多种数据库。

## 技术栈

### 后端
- **FastAPI** - 高性能 Python Web 框架
- **SQLAlchemy** - ORM 框架
- **asyncpg** - PostgreSQL 异步驱动
- **PyMySQL** - MySQL 驱动
- **Pydantic** - 数据验证

### 前端
- **Vue 3** - 前端框架
- **Element Plus** - UI 组件库
- **Pinia** - 状态管理
- **Vue Router** - 路由管理
- **Monaco Editor** - SQL 编辑器

### 元数据库
- **MySQL** - 存储连接配置和查询历史

## 项目结构（DDD 架构）

```
database-helper/
├── backend/
│   ├── app/
│   │   ├── domain/          # 领域层
│   │   │   ├── connection/  # 数据库连接聚合
│   │   │   ├── table/       # 表结构聚合
│   │   │   ├── query/       # 查询聚合
│   │   │   └── shared/      # 共享内核
│   │   ├── application/     # 应用层
│   │   │   ├── connection/  # 连接用例
│   │   │   ├── database/    # 数据库操作用例
│   │   │   └── query/       # 查询用例
│   │   ├── infrastructure/  # 基础设施层
│   │   │   ├── database/    # 数据库适配器
│   │   │   ├── persistence/ # 持久化
│   │   │   └── config/      # 配置
│   │   ├── interfaces/      # 接口层 (API)
│   │   └── main.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── views/           # 页面
│   │   ├── api/             # API 接口
│   │   ├── stores/          # 状态管理
│   │   └── router/          # 路由
│   └── package.json
│
└── README.md
```

## 快速开始

### 1. 准备元数据库

首先需要创建 MySQL 元数据库：

```sql
CREATE DATABASE database_helper;
```

### 2. 启动后端

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 配置环境变量（可选，默认连接 localhost:3306）
# 创建 .env 文件：
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=database_helper

# 启动服务
uvicorn app.main:app --reload --port 8000
```

### 3. 启动前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

### 4. 访问应用

打开浏览器访问 http://localhost:5173

## 功能特性

### 连接管理
- 创建、编辑、删除数据库连接
- 测试连接是否成功
- 支持 PostgreSQL（后续扩展 MySQL、SQLite 等）

### 数据库浏览
- 查看 Schema 列表
- 查看表列表
- 查看表结构（列、类型、索引）
- 查看表数据（分页）

### SQL 查询
- SQL 编辑器（语法高亮）
- 执行查询
- 查询历史（持久化保存）
- 查询结果展示

## API 接口

### 连接管理
- `GET /api/connections` - 获取连接列表
- `POST /api/connections` - 创建连接
- `GET /api/connections/{id}` - 获取单个连接
- `PUT /api/connections/{id}` - 更新连接
- `DELETE /api/connections/{id}` - 删除连接
- `POST /api/connections/test` - 测试连接

### 数据库浏览
- `GET /api/databases/{id}/schemas` - 获取 Schema 列表
- `GET /api/databases/{id}/tables` - 获取表列表
- `GET /api/databases/{id}/tables/{name}` - 获取表结构
- `GET /api/databases/{id}/tables/{name}/data` - 获取表数据

### 查询
- `POST /api/queries/execute` - 执行 SQL
- `GET /api/queries/history/{id}` - 获取查询历史

## 后续扩展

- MySQL 数据库支持
- SQLite 数据库支持
- MongoDB 数据库支持
- Redis 数据库支持
- 数据导出功能
- 表结构可视化图表
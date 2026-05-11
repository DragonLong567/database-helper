# Database Helper 项目配置

## 开发环境

- **Conda 环境**: `database-helper`
- **Python 版本**: 3.13
- **后端端口**: 7000
- **前端端口**: 5173

## 激活环境

Windows:
```
activate.bat
```

Linux/Mac:
```
source activate.sh
```

## 启动服务

### 后端
```bash
conda run -n database-helper python -m app.main
# 或者激活环境后:
conda activate database-helper
cd backend
python -m app.main
```

### 前端
```bash
cd frontend
npm run dev
```

## 数据库配置

在 `backend/.env` 文件中配置 MySQL 元数据库:
```
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=database_helper
```
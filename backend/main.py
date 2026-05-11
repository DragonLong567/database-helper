import sys
import os

# 确保 backend 目录在 sys.path 中
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# 切换工作目录到 backend
os.chdir(backend_dir)

from app.main import app

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=7000,
        timeout_keep_alive=30,
        limit_concurrency=100,
    )
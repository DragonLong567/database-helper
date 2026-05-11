from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.infrastructure.config.settings import settings
from app.infrastructure.persistence.database import init_db
from app.infrastructure.middleware import ExceptionMiddleware
from app.interfaces.api.router import api_router
from app.interfaces.schemas.response import ApiResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(ExceptionMiddleware)

app.include_router(api_router, prefix="/api")


@app.get("/")
async def root():
    return ApiResponse.success(
        data={"name": settings.app_name, "version": settings.app_version},
        msg="服务运行正常"
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7000)
from fastapi import APIRouter

from app.interfaces.api.v1.connections import router as connections_router
from app.interfaces.api.v1.databases import router as databases_router
from app.interfaces.api.v1.queries import router as queries_router

api_router = APIRouter()

api_router.include_router(connections_router, prefix="/connections", tags=["connections"])
api_router.include_router(databases_router, prefix="/databases", tags=["databases"])
api_router.include_router(queries_router, prefix="/queries", tags=["queries"])
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.infrastructure.persistence.database import get_db
from app.application.database.service import DatabaseService
from app.application.database.dto import QueryExecuteDTO
from app.interfaces.schemas.response import ApiResponse

router = APIRouter()


@router.post("/execute")
async def execute_query(dto: QueryExecuteDTO, db: Session = Depends(get_db)):
    service = DatabaseService(db)
    result = await service.execute_query(
        dto.connection_id,
        dto.sql,
        dto.schema_name,
        dto.limit,
        dto.timeout,
    )
    return ApiResponse.success(data=result)


@router.get("/history/{connection_id}")
async def get_query_history(
    connection_id: int,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    service = DatabaseService(db)
    result = await service.get_query_history(connection_id, limit)
    return ApiResponse.success(data=result)
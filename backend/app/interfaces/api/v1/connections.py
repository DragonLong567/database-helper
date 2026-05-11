from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.infrastructure.persistence.database import get_db
from app.infrastructure.exceptions import BusinessException
from app.application.connection.service import ConnectionService
from app.application.connection.dto import (
    ConnectionCreateDTO,
    ConnectionUpdateDTO,
    ConnectionResponseDTO,
    TestConnectionDTO,
)
from app.interfaces.schemas.response import ApiResponse

router = APIRouter()


@router.post("/")
async def create_connection(
    dto: ConnectionCreateDTO,
    db: Session = Depends(get_db),
) -> ApiResponse[ConnectionResponseDTO]:
    service = ConnectionService(db)
    result = await service.create_connection(dto)
    return ApiResponse.success(data=result, msg="连接创建成功")


@router.get("/")
async def get_connections(db: Session = Depends(get_db)) -> ApiResponse[list[ConnectionResponseDTO]]:
    service = ConnectionService(db)
    result = await service.get_connections()
    return ApiResponse.success(data=result)


@router.get("/{id}")
async def get_connection(id: int, db: Session = Depends(get_db)) -> ApiResponse[ConnectionResponseDTO]:
    service = ConnectionService(db)
    result = await service.get_connection(id)
    if not result:
        raise BusinessException(msg="连接不存在")
    return ApiResponse.success(data=result)


@router.put("/{id}")
async def update_connection(
    id: int,
    dto: ConnectionUpdateDTO,
    db: Session = Depends(get_db),
) -> ApiResponse[ConnectionResponseDTO]:
    service = ConnectionService(db)
    result = await service.update_connection(id, dto)
    if not result:
        raise BusinessException(msg="连接不存在")
    return ApiResponse.success(data=result, msg="连接更新成功")


@router.delete("/{id}")
async def delete_connection(id: int, db: Session = Depends(get_db)) -> ApiResponse[None]:
    service = ConnectionService(db)
    success = await service.delete_connection(id)
    if not success:
        raise BusinessException(msg="连接不存在")
    return ApiResponse.success(msg="连接删除成功")


@router.post("/test")
async def test_connection(dto: TestConnectionDTO, db: Session = Depends(get_db)) -> ApiResponse[None]:
    service = ConnectionService(db)
    success = await service.test_connection(dto)
    if not success:
        raise BusinessException(msg="连接测试失败")
    return ApiResponse.success(msg="连接测试成功")
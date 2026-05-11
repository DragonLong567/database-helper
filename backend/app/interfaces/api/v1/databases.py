from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional

from app.infrastructure.persistence.database import get_db
from app.application.database.service import DatabaseService
from app.application.database.dto import TableDataRequestDTO, RowUpdateDTO, RowDeleteDTO
from app.interfaces.schemas.response import ApiResponse

router = APIRouter()


@router.get("/{connection_id}/schemas")
async def get_schemas(connection_id: int, db: Session = Depends(get_db)):
    service = DatabaseService(db)
    result = await service.get_schemas(connection_id)
    return ApiResponse.success(data=result)


@router.get("/{connection_id}/tables")
async def get_tables(
    connection_id: int,
    schema: Optional[str] = None,
    db: Session = Depends(get_db),
):
    service = DatabaseService(db)
    result = await service.get_tables(connection_id, schema)
    return ApiResponse.success(data=result)


@router.get("/{connection_id}/tables/{table_name}")
async def get_table_detail(
    connection_id: int,
    table_name: str,
    schema: Optional[str] = None,
    db: Session = Depends(get_db),
):
    service = DatabaseService(db)
    result = await service.get_table_detail(connection_id, table_name, schema)
    return ApiResponse.success(data=result)


@router.get("/{connection_id}/tables/{table_name}/data")
async def get_table_data(
    connection_id: int,
    table_name: str,
    schema: Optional[str] = None,
    page: int = 1,
    page_size: int = 100,
    order_by: Optional[str] = None,
    order_desc: bool = False,
    db: Session = Depends(get_db),
):
    service = DatabaseService(db)
    dto = TableDataRequestDTO(
        connection_id=connection_id,
        table_name=table_name,
        schema=schema,
        page=page,
        page_size=page_size,
        order_by=order_by,
        order_desc=order_desc,
    )
    result = await service.get_table_data(dto)
    return ApiResponse.success(data=result)


@router.post("/{connection_id}/rows/update")
async def update_row(dto: RowUpdateDTO, db: Session = Depends(get_db)):
    service = DatabaseService(db)
    result = await service.update_row(dto)
    if result.has_error:
        return ApiResponse.error(msg=result.error_message or "更新失败")
    return ApiResponse.success(data=result, msg="更新成功")


@router.post("/{connection_id}/rows/delete")
async def delete_row(dto: RowDeleteDTO, db: Session = Depends(get_db)):
    service = DatabaseService(db)
    result = await service.delete_row(dto)
    if result.has_error:
        return ApiResponse.error(msg=result.error_message or "删除失败")
    return ApiResponse.success(data=result, msg="删除成功")
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.infrastructure.exceptions import BusinessException
from app.interfaces.schemas.response import ApiResponse


class ExceptionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        try:
            response = await call_next(request)
            return response
        except BusinessException as e:
            return JSONResponse(
                status_code=200,
                content=ApiResponse.error(msg=e.msg, code=e.code).model_dump(),
            )
        except ValueError as e:
            return JSONResponse(
                status_code=200,
                content=ApiResponse.error(msg=str(e)).model_dump(),
            )
        except Exception as e:
            return JSONResponse(
                status_code=200,
                content=ApiResponse.error(msg=f"服务器内部错误: {str(e)}").model_dump(),
            )
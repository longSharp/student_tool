from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.schemas import BaseResponse
from logger import logger


class CustomException(Exception):
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message


async def exception_handler(request: Request, exc: Exception):
    logger.error(exc)
    return JSONResponse(
        content=BaseResponse.error(
            code=500,
            message=str(exc)
        ).dict(),
        status_code=200,  # 固定返回 200，用 code 表示错误
    )


async def http_exception_handler(request: Request, exc: HTTPException):
    logger.error(exc)
    return JSONResponse(
        content=BaseResponse.error(
            code=exc.status_code,
            message=exc.detail
        ).dict(),
        status_code=200,  # 固定返回 200，用 code 表示错误
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.error(exc)
    return JSONResponse(
        content=BaseResponse.error(
            code=400,
            message="参数校验失败"
        ).dict(),
        status_code=200,
    )


async def custom_exception_handler(request: Request, exc: CustomException):
    logger.error(exc)
    return JSONResponse(
        content=BaseResponse.error(
            code=exc.code,
            message=exc.message
        ).dict(),
        status_code=200,  # 固定返回 200，用 code 表示错误
    )


def register_exception_handlers(app):
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(CustomException, custom_exception_handler)
    app.add_exception_handler(Exception, exception_handler)

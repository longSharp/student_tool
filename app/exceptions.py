from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

app = FastAPI()

class CustomException(Exception):
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message

# 全局异常拦截器
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    if isinstance(exc, CustomException):
        return JSONResponse(
            status_code=200,  # 仍然返回 200，但 code 表示错误
            content={
                "code": exc.code,
                "message": exc.message,
                "data": None
            }
        )
    elif isinstance(exc, RequestValidationError):
        # FastAPI 参数校验错误
        return JSONResponse(
            status_code=200,
            content={
                "code": 400,
                "message": "参数校验失败",
                "data": None
            }
        )
    else:
        # 其他未捕获的异常
        return JSONResponse(
            status_code=200,
            content={
                "code": 500,
                "message": "服务器内部错误",
                "data": None
            }
        )
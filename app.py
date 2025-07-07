from fastapi import FastAPI
from app.exceptions import register_exception_handlers, CustomException
from app.routers import gonxueyun
from app.schemas import BaseResponse

app = FastAPI()
register_exception_handlers(app)  # 注册异常拦截器
app.include_router(gonxueyun.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=11001)

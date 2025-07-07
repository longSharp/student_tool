from typing import Annotated, Optional
from fastapi import Header
from app.exceptions import CustomException


# 自定义 Token 校验逻辑
async def verify_token(authorization: Annotated[Optional[str], Header()] = None):
    # if authorization is None:
    #     raise CustomException(code=401, message="Authorization header is missing")
    # if not authorization.startswith("Bearer "):
    #     raise CustomException(code=401, message="Token must be 'Bearer <token>'")
    # token = authorization[7:]  # 去掉 "Bearer " 前缀
    # if check_token(token):  # 替换为你的校验逻辑（如 JWT、数据库查询等）
    #     raise CustomException(code=401, message="Invalid token")
    # return token  # 返回校验后的 Token（可选）
    pass

# def check_token(token):
#     # TODO 校验逻辑
#     return True

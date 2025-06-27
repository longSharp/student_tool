from pydantic import BaseModel, Generic, TypeVar
from typing import Optional, Generic

T = TypeVar('T')  # 泛型，用于 data 字段

class BaseResponse(BaseModel, Generic[T]):
    code: int = 200  # 状态码，默认 200
    message: str = "success"  # 返回消息，默认 "success"
    data: Optional[T] = None  # 返回数据，可以是任意类型

    class Config:
        json_schema_extra = {
            "example": {
                "code": 200,
                "message": "success",
                "data": {"key": "value"}
            }
        }
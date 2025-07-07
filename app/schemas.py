from pydantic import BaseModel
from typing import Optional, TypeVar, Generic

T = TypeVar("T")


class BaseResponse(BaseModel, Generic[T]):  # 继承 GenericModel
    code: int = 200
    message: str = "success"
    data: Optional[T] = None

    @classmethod
    def success(cls, data: T = None):
        return cls(code=200, message="success", data=data)

    @classmethod
    def error(cls, code: int, message: str):
        return cls(code=code, message=message, data=None)

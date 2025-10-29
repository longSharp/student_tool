from typing import Optional

from pydantic import BaseModel, Field

from coreApi.XixunyunLogicApi import ReportTypeRange, UploadBusinessType


class XixunyunBaseRequest(BaseModel):
    account: Optional[str] = Field(None)
    schoolId: Optional[str] = Field(None)
    token: Optional[str] = Field(None)
    userInfo: Optional[str] = Field(None)
    password: Optional[str] = Field(None)
    file: Optional[str] = Field(None)
    clockType: Optional[UploadBusinessType] = Field(UploadBusinessType.SIGN_IN)


class XixunyunLoginRequest(XixunyunBaseRequest):
    pass


class XixunyunClockInRequest(XixunyunBaseRequest):
    remark: str
    longitude: float
    latitude: float
    address: str
    comment: str
    province: str
    city: str
    district: str
    addressName: str


class XixunyunClockReportRequest(XixunyunBaseRequest):
    type: ReportTypeRange


class XixunyunClockSummaryRequest(XixunyunBaseRequest):
    startDate: str
    endDate: str

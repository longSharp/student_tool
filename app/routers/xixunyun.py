from fastapi import APIRouter, Depends, Body

from app.dependencies import verify_token
from app.models.xixunyun import XixunyunLoginRequest, XixunyunClockInRequest, XixunyunClockReportRequest, \
    XixunyunClockSummaryRequest
from app.schemas import BaseResponse
from coreApi.XixunyunLogicApi import XixunyClient, ClockInRequestParams, ClockInType

router = APIRouter(prefix="/xxy", tags=["xixunyun"], dependencies=[Depends(verify_token)])


def get_xixuny_client(
    dto: XixunyunLoginRequest = Body(...)
) -> XixunyClient:
    """创建并返回XixunyClient实例"""
    client = XixunyClient.new_instance(dto.account, dto.password, dto.schoolId, dto.token, dto.userInfo)
    img_url = None
    if dto.file:
        img_url = client.upload_image_from_url(
            dto.file,
            dto.clockType)
    dto.file = img_url
    return client


@router.post("/login")
async def login(
        dto: XixunyunLoginRequest = Body(...),
        client: XixunyClient = Depends(get_xixuny_client)
):
    user_info = client.login()
    return BaseResponse.success(user_info)


@router.post("/clockIn")
async def clockIn(
        dto: XixunyunClockInRequest = Body(...),
        client: XixunyClient = Depends(get_xixuny_client)
):
    request_params = ClockInRequestParams()
    request_params.file = dto.file
    request_params.remark = dto.remark
    request_params.longitude = dto.longitude
    request_params.latitude = dto.latitude
    request_params.address = dto.address
    request_params.comment = dto.comment
    request_params.province = dto.province
    request_params.city = dto.city
    request_params.district = dto.district
    request_params.address_name = dto.addressName
    client.sign_in(request_params)
    return BaseResponse.success(client.config.get_user_info_all())


@router.post("/clockReport")
async def clockReport(
        dto: XixunyunClockReportRequest = Body(...),
        client: XixunyClient = Depends(get_xixuny_client)
):
    client.clock_report(dto.type, dto.file)
    return BaseResponse.success(client.config.get_user_info_all())


@router.post("/clockSummary")
async def clockSummary(
        dto: XixunyunClockSummaryRequest = Body(...),
        client: XixunyClient = Depends(get_xixuny_client)
):
    client.clock_summary(dto.startDate, dto.endDate, dto.file)
    return BaseResponse.success(client.config.get_user_info_all())

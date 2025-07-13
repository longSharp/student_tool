import json
from typing import List, Literal

from fastapi import APIRouter, Path, Query, Body, Header, Depends, File, Request
from app.dependencies import verify_token
from app.schemas import BaseResponse
from coreApi.FileUploadApi import upload
from coreApi.MainLogicApi import ApiClient
from llm.qwen_llm import QwenLLM
from util.ClockUtil import perform_clock_in, submit_daily_report, submit_weekly_report, submit_monthly_report
from util.Config import ConfigManager
from logger import logger

router = APIRouter(prefix="/gxy", tags=["gonxueyun"], dependencies=[Depends(verify_token)])


@router.post("/test/{test_id}")
async def read_users(
        test_id=Path(...),
        test_query=Query(None),
        sessionId=Header(None),
        item=Body(...)
):
    return BaseResponse.success({
        "path": test_id,
        "query": test_query,
        "body": item,
        "header": sessionId
    })


@router.post("/test_ai")
async def test_id(
        test_query=Query(None)
):
    llm = QwenLLM(api_key="sk-02bd21ded17c4dbba4c345fc4965534c")
    content = llm.llm_response(test_query)
    return BaseResponse.success({
        "query": test_query,
        "content": content
    })


@router.get("/get_ip")
async def get_ip(request: Request):
    forwarded = request.headers.get("X-Forwarded-For")
    client_ip2 = request.client.host
    real_ip = ""
    if forwarded:
        client_ip1 = forwarded.split(",")[0]
    else:
        real_ip = request.headers.get("X-Real-IP")
        client_ip1 = real_ip or request.client.host
    return BaseResponse.success({
        "real_ip": real_ip,
        "client_ip1": client_ip1,
        "client_ip2": client_ip2
    })


@router.post("/login")
async def login(
        user=Body(...)
):
    logger.info(f"开始登入...")
    try:
        config = {
            "config": {
                "user": {
                    **user
                }
            }
        }
        conf = ConfigManager(config=config)
        api_client = ApiClient(conf)
        # 登入
        api_client.login()
        # 获取实习计划
        api_client.fetch_internship_plan()
        return BaseResponse.success({
            **api_client.config.config
        })
    except Exception as ex:
        logger.error(ex)
        return BaseResponse.error(-1, str(ex))


@router.post("/upload_img")
async def upload_img(
        files: List[bytes] = File(),
        token=Query(None),
        snowFlakeId=Query(None),
        roleKey=Query(None),
        userId=Query(None)):
    logger.info(f"开始上传...")
    try:
        config = {
            "config": {
                "userInfo": {
                    "token": token,
                    "userId": userId,
                    "roleKey": roleKey
                }
            }
        }
        conf = ConfigManager(config=config)
        api_client = ApiClient(conf)
        upload_token = api_client.get_upload_token()
        paths = upload(upload_token, snowFlakeId, userId, files)
        return BaseResponse.success({
            "paths": paths,
            **api_client.config.config
        })
    except Exception as ex:
        logger.error(ex)
        return BaseResponse.error(-1, str(ex))


@router.post("/clock_in")
async def clock_in(
        config=Body(...)):
    logger.info(f"开始打卡...")
    try:
        conf = ConfigManager(config=config)
        api_client = ApiClient(conf)
        api_client.fetch_internship_plan()
        resp = perform_clock_in(api_client, conf)
        if resp["status"] != "success":
            return BaseResponse.error(-1, resp["message"])
        return BaseResponse.success({
            **api_client.config.config
        })
    except Exception as ex:
        logger.error(ex)
        return BaseResponse.error(-1, str(ex))


@router.post("/clock_report")
async def clock_report(
        report_type: Literal["day", "week", "month"] = Query(None),
        config=Body(...)):
    logger.info(f"开始报告...")
    try:
        conf = ConfigManager(config=config)
        api_client = ApiClient(conf)
        # 获取实习计划
        api_client.fetch_internship_plan()
        resp = {}
        if report_type == "day":
            logger.info(f"开始日报...")
            resp = submit_daily_report(api_client, conf)
        if report_type == "week":
            logger.info(f"开始周报...")
            resp = submit_weekly_report(api_client, conf)
        if report_type == "month":
            logger.info(f"开始月报...")
            resp = submit_monthly_report(api_client, conf)
        if resp["status"] != "success":
            return BaseResponse.error(-1, resp["message"])
        return BaseResponse.success({
            **api_client.config.config
        })
    except Exception as ex:
        logger.error(ex)
        return BaseResponse.error(-1, str(ex))

# if __name__ == '__main__':
#     try:
#         config = {
#             "config": {
#                 "user": {
#                     "phone": "",
#                     "":
#                 }
#             }
#         }
#         conf = ConfigManager(config=config)
#         api_client = ApiClient(conf)
#         # 登入
#         api_client.login()
#         # 获取实习计划
#         api_client.fetch_internship_plan()
#         return BaseResponse.success({
#             **api_client.config.config
#         })
#     except Exception as ex:
#         logger.error(ex)
#         return BaseResponse.error(-1, str(ex))
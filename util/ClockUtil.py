from datetime import datetime
from typing import Dict, Any
from logger import logger

from coreApi.AiServiceClient import generate_article
from coreApi.FileUploadApi import download_images_to_bytes, upload
from coreApi.MainLogicApi import ApiClient
from util.Config import ConfigManager
from util.FileUploader import upload_img
from util.HelperFunctions import desensitize_name, is_holiday


def perform_clock_in(api_client: ApiClient, config: ConfigManager) -> Dict[str, Any]:
    """
    执行打卡操作。

    Args:
        api_client (ApiClient): ApiClient 实例。
        config (ConfigManager): 配置管理器。

    Returns:
        Dict[str, Any]: 执行结果。
    """
    try:
        current_time = datetime.now()
        checkin_type = config.get_value("config.clockIn.clockType")
        display_type = config.get_value("config.clockIn.displayType")
        planId = config.get_value("planInfo.planId")
        last_checkin_info = api_client.get_checkin_info()
        # 检查是否已经打过卡
        if last_checkin_info and last_checkin_info["type"] == checkin_type and planId == last_checkin_info["planId"]:
            last_checkin_time = datetime.strptime(
                last_checkin_info["createTime"], "%Y-%m-%d %H:%M:%S"
            )
            if last_checkin_time.date() == current_time.date():
                logger.info(f"今日 {display_type} 卡已打，无需重复打卡")
                return {
                    "status": "skip",
                    "message": f"今日 {display_type} 卡已打，无需重复打卡",
                    "task_type": "打卡",
                }

        user_name = desensitize_name(config.get_value("userInfo.nikeName"))
        logger.info(f"用户 {user_name} 开始 {display_type} 打卡")

        # 打卡图片和备注
        attachments = get_attachments(config, api_client)
        description = ""
        # 设置打卡信息
        checkin_info = {
            "type": checkin_type,
            "lastDetailAddress": last_checkin_info.get("address"),
            "attachments": attachments or None,
            "description": description,
        }

        api_client.submit_clock_in(checkin_info)
        logger.info(f"用户 {user_name} {display_type} 打卡成功")

        return {
            "status": "success",
            "message": f"{display_type}打卡成功",
            "task_type": "打卡",
            "details": {
                "姓名": config.get_value("userInfo.nikeName"),
                "打卡类型": display_type,
                "打卡时间": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "打卡地点": config.get_value("config.clockIn.location.address"),
            },
        }
    except Exception as e:
        logger.error(f"打卡失败: {e}")
        return {"status": "fail", "message": f"打卡失败: {str(e)}", "task_type": "打卡"}


def submit_daily_report(api_client: ApiClient, config: ConfigManager) -> Dict[str, Any]:
    """
    提交日报。

    Args:
        api_client (ApiClient): ApiClient 实例。
        config (ConfigManager): 配置管理器。
    Returns:
        Dict[str, Any]: 执行结果。
    """
    current_time = datetime.now()
    try:
        # 获取历史提交记录
        submitted_reports_info = api_client.get_submitted_reports_info("day")
        submitted_reports = submitted_reports_info.get("data", [])
        # 检查是否已经提交过今天的日报
        if submitted_reports:
            last_report = submitted_reports[0]
            last_submit_time = datetime.strptime(
                last_report["createTime"], "%Y-%m-%d %H:%M:%S"
            )
            if last_submit_time.date() == current_time.date():
                logger.info("今天已经提交过日报，跳过本次提交")
                return {
                    "status": "skip",
                    "message": "今天已经提交过日报",
                    "task_type": "日报提交",
                }

        job_info = api_client.get_job_info()
        report_count = submitted_reports_info.get("flag", 0) + 1
        content = generate_article(config, f"第{report_count}天日报", job_info, 120)

        # 上传图片并获取附件
        attachments = get_attachments(config, api_client)
        report_info = {
            "title": f"第{report_count}天日报",
            "content": content,
            "attachments": attachments,
            "reportType": "day",
            "jobId": job_info.get("jobId", None),
            "reportTime": current_time.strftime("%Y-%m-%d %H:%M:%S"),
            "formFieldDtoList": api_client.get_from_info(7),
        }
        api_client.submit_report(report_info)

        logger.info(
            f"第{report_count}天日报已提交，提交时间：{current_time.strftime('%Y-%m-%d %H:%M:%S')}"
        )
        return {
            "status": "success",
            "message": f"第{report_count}天日报已提交",
            "task_type": "日报提交",
            "details": {
                "日报标题": f"第{report_count}天日报",
                "提交时间": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "附件": attachments,
            },
            "report_content": content,
        }
    except Exception as e:
        logger.error(f"日报提交失败: {e}")
        return {
            "status": "fail",
            "message": f"日报提交失败: {str(e)}",
            "task_type": "日报提交",
        }


def submit_weekly_report(
        api_client: ApiClient, config: ConfigManager
) -> Dict[str, Any]:
    """提交周报

    Args:
        config (ConfigManager): 配置管理器。
        api_client (ApiClient): ApiClient 实例。

    Returns:
        Dict[str, Any]: 执行结果。
    """
    try:
        # 获取当前周信息
        current_week_info = api_client.get_weeks_date()[0]
        # 获取历史提交记录
        submitted_reports_info = api_client.get_submitted_reports_info("week")
        submitted_reports = submitted_reports_info.get("data", [])
        # 获取当前周数
        week = submitted_reports_info.get("flag", 0) + 1
        current_week_string = f"第{week}周"
        # 检查是否已经提交过本周的周报
        if submitted_reports:
            last_report = submitted_reports[0]
            if last_report.get("weeks") == current_week_string:
                logger.info("本周已经提交过周报，跳过本次提交")
                return {
                    "status": "skip",
                    "message": "本周已经提交过周报",
                    "task_type": "周报提交",
                }

        job_info = api_client.get_job_info()
        content = generate_article(config, f"第{week}周周报", job_info, 300)
        # 上传图片并获取附件
        attachments = get_attachments(config, api_client)
        report_info = {
            "title": f"第{week}周周报",
            "content": content,
            "attachments": attachments,
            "reportType": "week",
            "endTime": current_week_info.get("endTime"),
            "startTime": current_week_info.get("startTime"),
            "jobId": job_info.get("jobId", None),
            "weeks": current_week_string,
            "formFieldDtoList": api_client.get_from_info(8),
        }
        api_client.submit_report(report_info)

        logger.info(
            f"第{week}周周报已提交，开始时间：{current_week_info.get('startTime')},结束时间：{current_week_info.get('endTime')}"
        )
        return {
            "status": "success",
            "message": f"第{week}周周报已提交",
            "task_type": "周报提交",
            "details": {
                "周报标题": f"第{week}周周报",
                "开始时间": current_week_info.get("startTime"),
                "结束时间": current_week_info.get("endTime"),
                "附件": attachments,
            },
            "report_content": content,
        }
    except Exception as e:
        logger.error(f"周报提交失败: {e}")
        return {
            "status": "fail",
            "message": f"周报提交失败: {str(e)}",
            "task_type": "周报提交",
        }


def submit_monthly_report(
        api_client: ApiClient, config: ConfigManager
) -> Dict[str, Any]:
    """提交月报

    Args:
        config (ConfigManager): 配置管理器。
        api_client (ApiClient): ApiClient 实例。

    Returns:
        Dict[str, Any]: 执行结果。
    """
    current_time = datetime.now()
    try:
        # 获取当前年月
        current_yearmonth = current_time.strftime("%Y-%m")

        # 获取历史提交记录
        submitted_reports_info = api_client.get_submitted_reports_info("month")
        submitted_reports = submitted_reports_info.get("data", [])

        # 检查是否已经提交过本月的月报
        if submitted_reports:
            last_report = submitted_reports[0]
            if last_report.get("yearmonth") == current_yearmonth:
                logger.info("本月已经提交过月报，跳过本次提交")
                return {
                    "status": "skip",
                    "message": "本月已经提交过月报",
                    "task_type": "月报提交",
                }

        job_info = api_client.get_job_info()
        month = submitted_reports_info.get("flag", 0) + 1
        content = generate_article(config, f"第{month}月月报", job_info, 300)

        # 上传图片并获取附件
        attachments = get_attachments(config, api_client)

        report_info = {
            "title": f"第{month}月月报",
            "content": content,
            "attachments": attachments,
            "yearmonth": current_yearmonth,
            "reportType": "month",
            "jobId": job_info.get("jobId", None),
            "formFieldDtoList": api_client.get_from_info(9),
        }
        api_client.submit_report(report_info)

        logger.info(f"第{month}月月报已提交，提交月份：{current_yearmonth}")

        return {
            "status": "success",
            "message": f"第{month}月月报已提交",
            "task_type": "月报提交",
            "details": {
                "月报标题": f"第{month}月月报",
                "提交月份": current_yearmonth,
                "附件": attachments,
            },
            "report_content": content,
        }
    except Exception as e:
        logger.error(f"月报提交失败: {e}")
        return {
            "status": "fail",
            "message": f"月报提交失败: {str(e)}",
            "task_type": "月报提交",
        }


def get_attachments(config, api_client):
    attachmentsStr = config.get_value("config.clockIn.attachments")
    # attachmentsStr = "https://longcm.oss-cn-beijing.aliyuncs.com/bb184ad4b791e9462d05b6ad776b254bda90483708ba67e23d9fcf50ccf8a30f.png"
    listByte = download_images_to_bytes(attachmentsStr)
    attachments = ""
    logger.info(f"上传{len(listByte)}张图片")
    if len(listByte) > 0:
        upload_token = api_client.get_upload_token()
        snowFlakeId = config.get_value("userInfo.orgJson.snowFlakeId")
        userId = config.get_value("userInfo.userId")
        attachments = upload(upload_token, snowFlakeId, userId, listByte)
    return attachments

import json
import math
import os
import time
import uuid
from enum import Enum
from io import BytesIO
from mimetypes import guess_type

import requests
import rsa
import base64
from datetime import datetime, timedelta
import calendar

from coreApi.AiServiceClient import generate_xixunyun_article
from coreApi.FileUploadApi import download_images_to_bytes
from coreApi.XixunyunLogicApi import XixunyClient, UploadBusinessType, ClockInRequestParams, ClockInType, \
    ReportTypeRange, get_report_type_text
from llm.qwen_llm import QwenLLM
from util.XixunyunConfig import XixunyunConfig



def get_token(account, password, school_id):
    self = {
        "from_shebei": "app",
        "shebei_version": "5.1.3",
        "platform": "android",
        "school_id": school_id,
        "mac": "7C:F3:1B:BB:F1:C4",
        "account": account,
        "password": password,
        "model": "LM-G820"
    }
    zhu_url = "https://api.xixunyun.com/login/api"
    fujia_url = f'from={self["from_shebei"]}&version={self["shebei_version"]}&platform={self["platform"]}&entrance_year=0&graduate_year=0&school_id={self["school_id"]}'

    url = f"{zhu_url}?{fujia_url}"
    headers = {
        'Host': 'api.xixunyun.com',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept-Encoding': 'gzip',
        'User-Agent': 'okhttp/3.8.1'
    }

    data = {
        'app_version': self["shebei_version"],
        'registration_id': '',
        'uuid': 'fd9dc13a49cc850c',
        'request_source': '3',
        'platform': 'android',
        'mac': self["mac"],
        'password': self["password"],
        'system': '8',
        'school_id': self["school_id"],
        'model': self["model"],
        'app_id': 'cn.vanber.xixunyun.saas',
        'account': self["account"],
        'key': ''
    }

    print(f"发送请求：{data}")
    try:
        response = requests.post(url, headers=headers, data=data, timeout=6)
    except requests.exceptions.Timeout:
        print("请求超时，可能是网络问题")
        return "请求超时，可能是网络问题"
    except requests.exceptions.RequestException as e:
        print("请求异常", e)
        return "请求异常"
    responseData = response.json()
    print(responseData)
    print(responseData['data']['token'])
    return responseData['data']['token']


# def get_qiandao(request_params: ClockInRequestParams):
#     zhu_url = "https://api.xixunyun.com/signin_rsa"
#     url = f"{zhu_url}"
#     headers = {
#         "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
#         "Accept": "application/json, text/javascript, */*; q=0.01",
#         "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
#         "Referer": "https://www.xixunyun.com/",
#         "X-Requested-With": "XMLHttpRequest",
#         "Authorization": request_params.token
#     }
#
#     params = request_params.getRequestParams()
#     data = request_params.getRequestBody()
#     try:
#         response = requests.post(url, headers=headers, data=data, params=params)
#     except requests.exceptions.Timeout:
#         return "error", '请求超时，可能是网络问题'
#     except requests.exceptions.RequestException as e:
#         return "error", "请求异常"
#
#     print(response.text)
#     response_json = response.json()


# 获取习讯云打卡历史列表
def get_history_sign(token):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://www.xixunyun.com/",
        "X-Requested-With": "XMLHttpRequest"
    }
    req = requests.get(
        'https://api.xixunyun.com/signin/student/8179963?token=05e34712f2dec14f6ca7ef8bebed6f61&status=&start_time=&end_time=&page_no=1&page_size=15',
        headers=headers
    )
    print(req.text)


# 获取日报，周报，月报设置
def get_setting(token, report_type: ReportTypeRange):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://www.xixunyun.com/",
        "X-Requested-With": "XMLHttpRequest"
    }
    params = {
        "token": token,
        "business_type": report_type.value
    }
    req = requests.get(
        'https://api.xixunyun.com/Reports/Setting',
        params=params,
        headers=headers
    )
    print(req.text)
    response = req.json()
    if 'code' not in response or response['code'] != 20000:
        raise ValueError(response['message'])
    return response['data']


# 获取日报周报月报开始结束日期
def get_start_end_date(report_type: ReportTypeRange):
    now = datetime.now()
    format_str = "%Y/%m/%d"
    if report_type == ReportTypeRange.DAY:
        now_date = now.strftime(format_str)
        return now_date, now_date

    if report_type == ReportTypeRange.WEEK:
        today = datetime.now().date()
        # 计算本周一（weekday()返回0-6，0是周一）
        start_of_week = today - timedelta(days=today.weekday())
        # 计算本周日（周一+6天）
        end_of_week = start_of_week + timedelta(days=6)

        # 格式化为yyyy/MM/dd
        formatted_start = start_of_week.strftime(format_str)
        formatted_end = end_of_week.strftime(format_str)
        return formatted_start, formatted_end

    if report_type == ReportTypeRange.MONTH:
        today = datetime.now().date()
        # 本月第一天
        first_day = today.replace(day=1)
        # 本月最后一天
        _, last_day_num = calendar.monthrange(today.year, today.month)
        last_day = today.replace(day=last_day_num)
        # 格式化为yyyy/MM/dd
        formatted_first = first_day.strftime("%Y/%m/%d")
        formatted_last = last_day.strftime("%Y/%m/%d")
        return formatted_first, formatted_last
    return "", ""


def clock_report(token, report_type: ReportTypeRange):
    content = get_setting(token, report_type)
    content[0]["content"] = "嘻嘻哈哈"
    content[1]["content"] = "嘻嘻哈哈"
    content[2]["content"] = "嘻嘻哈哈"
    url = "https://api.xixunyun.com/Reports/StudentOperator"
    params = {
        "token": token
    }
    start_date, end_date = get_start_end_date(report_type)
    requestData = {
        "business_type": report_type.value,
        "start_date": start_date,
        "end_date": end_date,
        "content": json.dumps(content),
        "attachment": ""
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://www.xixunyun.com/",
        "X-Requested-With": "XMLHttpRequest",
        "authorization": token
    }
    response = requests.post(
        url=url,
        data={
            **requestData
        },
        headers=headers,
        params=params
    )
    print(response.text)
    responseData = response.json()
    if 'code' not in responseData or responseData['code'] != 20000:
        raise ValueError(responseData['message'])


def clock_summary(token):
    start_date = "2024/07/14"
    end_date = "2025/07/14"
    summary = """
        一、标题
            实习总结
        二、内容
        三、结尾
    """
    url = "https://api.xixunyun.com/inresury/add"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://www.xixunyun.com/",
        "X-Requested-With": "XMLHttpRequest",
        "authorization": token
    }
    params = {
        "token": token
    }
    form_data = {
        "start": start_date,
        "end": end_date,
        "summary": summary
    }
    response = requests.post(
        url=url,
        data={
            **form_data
        },
        headers=headers,
        params=params
    )
    print(response.text)
    responseData = response.json()
    if 'code' not in responseData or responseData['code'] != 20000:
        raise ValueError(responseData['message'])


def login(account, password, school_id):
    url = "https://api.xixunyun.com/login/admin"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://www.xixunyun.com/",
        "X-Requested-With": "XMLHttpRequest",
        "content-type": "application/x-www-form-urlencoded;charset=UTF-8"
    }
    form_data = {
        "j_data": encode_xiyun_login(account, password),
        "type": "web",
        "school_id": school_id,
        "alg": "en001"
    }
    response = requests.post(
        url=url,
        data={
            **form_data
        },
        headers=headers
    )
    print(response.text)
    responseData = response.json()
    if 'code' not in responseData or responseData['code'] != 20000:
        raise ValueError(responseData['message'])
    # 等待 1 秒（避免请求过快被拦截）
    time.sleep(3)
    return responseData["data"]


def encode_xiyun_login(username: str, password: str, extra_param: str = "1") -> str:
    """
    模拟习讯云登录加密函数（Python版）

    :param username: 登录账号
    :param password: 登录密码
    :param extra_param: 额外参数（默认为 "1"）
    :return: Base64 编码后的加密串
    """
    # 2. 拼接字符串：用户名;密码;额外参数
    raw_str = f"{username};{password};{extra_param}"
    # 3. Base64 编码（注意转成bytes再编码）
    encoded_bytes = base64.b64encode(raw_str.encode('utf-8'))
    encoded_str = encoded_bytes.decode('utf-8')
    return encoded_str


def get_student_base_info(token):
    url = "https://api.xixunyun.com/student/baseinfo/0"
    headers = {
        "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://dingding.xixunyun.com/",
        "X-Requested-With": "XMLHttpRequest",
        "authorization": token
    }
    params = {
        "token": token,
        "date": int(time.time() * 1000)
    }
    response = requests.get(url=url, params=params, headers=headers)
    print(response.text)
    responseData = response.json()
    if 'code' not in responseData or responseData['code'] != 20000:
        raise ValueError(responseData['message'])
    return responseData["data"]


import base64
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend


def rsa_encrypt(orig_data):
    public_key = """-----BEGIN PUBLIC KEY-----
                    MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDlYsiV3DsG+t8OFMLyhdmG2P2J4GJwmwb1rKKcDZmTxEphPiYTeFIg4IFEiqDCATAPHs8UHypphZTK6LlzANyTzl9LjQS6BYVQk81LhQ29dxyrXgwkRw9RdWaMPtcXRD4h6ovx6FQjwQlBM5vaHaJOHhEorHOSyd/deTvcS+hRSQIDAQAB
                    -----END PUBLIC KEY-----"""

    try:
        data_bytes = orig_data.encode('utf-8')
        # 加载公钥
        pub_key = serialization.load_pem_public_key(
            public_key.encode(),
            backend=default_backend()
        )

        # 使用PKCS1v15填充进行加密
        encrypted_data = pub_key.encrypt(
            data_bytes,
            padding.PKCS1v15()
        )

        # 返回base64编码的加密结果
        return base64.b64encode(encrypted_data).decode('utf-8')

    except Exception as e:
        raise Exception(f"加密失败: {str(e)}")


import requests
import json
from urllib.parse import urlencode


def sign_in(token, school_id, address, province, city, encrypted_lat, encrypted_long, address_name, file):
    api_url = "https://api.xixunyun.com/signin_rsa"

    # 构建表单数据
    data = {
        "address": address,
        "province": province,
        "city": city,
        "latitude": rsa_encrypt(encrypted_lat),
        "longitude": rsa_encrypt(encrypted_long),
        "remark": "8",
        "comment": "",
        "address_name": address_name,
        "change_sign_resource": "0",
        "file": file
    }

    # 构建查询参数
    params = {
        "token": token,
        "from": "app",
        "version": "5.1.3",
        "platform": "android",
        "entrance_year": "0",
        "graduate_year": "0",
        "school_id": school_id
    }

    # 设置请求头
    headers = {
        "User-Agent": "okhttp/3.8.0",
        "Accept-Encoding": "gzip",
        "Content-Type": "application/x-www-form-urlencoded"
    }

    try:
        # 发送POST请求
        response = requests.post(
            api_url,
            params=params,
            data=urlencode(data),
            headers=headers
        )

        # 检查请求是否成功
        response.raise_for_status()

        # 解析JSON响应
        result = response.json()

        # 检查响应码
        code = result.get("code")
        if code != 20000:
            message = result.get("message", "未知错误")
            return f"签到失败: {message}"

        return "签到成功"

    except requests.exceptions.RequestException as e:
        return f"请求失败: {e}"
    except json.JSONDecodeError as e:
        return f"解析响应数据失败: {e}"
    except Exception as e:
        return f"签到失败: {e}"


if __name__ == "__main__":
    # 登入
    config = XixunyunConfig("1220517043", "036023Lyq.", "1037")
    client = XixunyClient(config)
    login_info = client.login()

    # 上传图片
    img_url = client.upload_image_from_url(
        "https://longcm.oss-cn-beijing.aliyuncs.com/Snipaste_2025-10-26_17-10-01"
        ".png",
        UploadBusinessType.SIGN_IN)

    # 示例参数
    token = config.token
    school_id = "1037"
    address = "内蒙古自治区鄂尔多斯市杭锦旗锡尼镇锡尼南路西侧"
    province = "内蒙古自治区"
    city = "鄂尔多斯市"
    lat = "39.832029"
    long = "108.741093"
    address_name = "杭锦旗杨德新能源有限公司"

    result = sign_in(token, school_id, address, province, city, lat, long, address_name, img_url)
    print(result)

    # 打卡
    # request_params = ClockInRequestParams()
    # request_params.file = img_url
    # request_params.remark = ClockInType.CLOCK_IN.value
    # request_params.longitude = 116.57
    # request_params.latitude = 39.78
    # request_params.address = "北京市通州区马驹桥镇融商四路珠江四季悦城"
    # request_params.comment = ""
    # request_params.province = "北京市"
    # request_params.district = "通州区"
    # client.sign_in(request_params)

    # 日报
    # client.clock_report(ReportTypeRange.DAY)
    # # 周报
    # client.clock_report(ReportTypeRange.WEEK)
    # # 月报
    # client.clock_report(ReportTypeRange.MONTH)
    # 总结
    # client.clock_summary("2024/08/20", "2025/08/24", img_url)

    # 测试生成实习内容
    # json_content = client.get_setting(ReportTypeRange.DAY)
    # print(json.dumps(json_content))
    # system_prompt = (
    #     f"根据用户提供的信息填充内容，内容流畅且符合中文语法规范，"
    #     f"不得使用 Markdown 语法，字数不少于 500 字。"
    #     f"文章需与职位描述相关，根据提供的json内容，填充content，填充完毕原样返回json(带content内容)，以下是json字符串："
    #     f"{json.dumps(json_content)}"
    # )
    # job_info = {
    #     "job_address": client.config.get_base_info_value("address"),
    #     "company_name": client.config.get_base_info_value("company_name"),
    #     "job_name": client.config.get_base_info_value("job_name")
    # }
    # content = generate_xixunyun_article(get_report_type_text(ReportTypeRange.DAY), job_info, 500, system_prompt)
    # print(json.dumps(json.loads(content)))

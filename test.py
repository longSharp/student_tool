import json
import os
import time
import uuid
from enum import Enum

import requests
import rsa
import base64
from datetime import datetime, timedelta
import calendar

from coreApi.FileUploadApi import download_images_to_bytes


class ReportTypeRange(Enum):
    # 日报
    DAY = "day"
    # 周报
    WEEK = "week"
    # 月报
    MONTH = "month"
    # 总结
    SUMMARY = "summary"

def public_encrypt(raw_data):
    rsa_public_key = "-----BEGIN PUBLIC KEY-----\nMIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDlYsiV3DsG" \
                     "+t8OFMLyhdmG2P2J4GJwmwb1rKKcDZmTxEphPiYTeFIg4IFEiqDCA" \
                     "TAPHs8UHypphZTK6LlzANyTzl9LjQS6BYVQk81LhQ29dxyrXgwkRw9RdWa" \
                     "MPtcXRD4h6ovx6FQjwQlBM5vaHaJOHhEorHOSyd/deTvcS+hRSQIDAQAB\n-----END PUBLIC KEY-----"
    pub_key = rsa.PublicKey.load_pkcs1_openssl_pem(rsa_public_key)
    base46_enc = base64.b64encode(rsa.encrypt(raw_data.encode('utf-8'), pub_key))
    return base46_enc.decode('utf-8')

def encrypt(latitude, longitude):
    #纬度，经度
    # 要加密的经纬度数据
    # 设置公钥
    public_key_data = f'''-----BEGIN PUBLIC KEY-----
    MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDlYsiV3DsG+t8OFMLyhdmG2P2J4GJwmwb1rKKcDZmTxEphPiYTeFIg4IFEiqDCATAPHs8UHypphZTK6LlzANyTzl9LjQS6BYVQk81LhQ29dxyrXgwkRw9RdWaMPtcXRD4h6ovx6FQjwQlBM5vaHaJOHhEorHOSyd/deTvcS+hRSQIDAQAB
    -----END PUBLIC KEY-----'''
    public_key = rsa.PublicKey.load_pkcs1_openssl_pem(public_key_data)
    # 分别加密经度和纬度
    encrypted_longitude = rsa.encrypt(str(longitude).encode(), public_key)
    encrypted_latitude = rsa.encrypt(str(latitude).encode(), public_key)
    # 将加密后的数据转换为base64编码
    encrypted_longitude_base64 = base64.b64encode(encrypted_longitude)
    encrypted_latitude_base64 = base64.b64encode(encrypted_latitude)
    return encrypted_latitude_base64.decode(), encrypted_longitude_base64.decode(),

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

def get_qiandao(token):
    zhu_url = "https://api.xixunyun.com/signin_rsa"
    url = f"{zhu_url}"
    headers = {
        "Host": "api.xixunyun.com",
        "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
        "Accept-Encoding": "gzip",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://dingding.xixunyun.com/",
        "X-Requested-With": "XMLHttpRequest"
    }

    params = {
        "token": token,
        "version": "5.1.3",
        "entrance_year": "0",
        "graduate_year": "2025",
        "school_id": "885"
    }
    latitude_bs4, longitude_bs4 = encrypt("39.7828", "116.5722")
    data = {
        "address": "北京市通州区科创十四街5号靠近德为科技园区",
        "province": "北京市",
        "city": "通州区",
        "latitude": latitude_bs4,
        "remark": "8",
        "comment": "",
        "address_name": "德为科技园区",
        "change_sign_resource": 0,
        "longitude": longitude_bs4,
        "platform": "h5",
    }

    try:
        response = requests.post(url, headers=headers, data=data, params=params, timeout=10)
    except requests.exceptions.Timeout:
        return "error", '请求超时，可能是网络问题'
    except requests.exceptions.RequestException as e:
        return "error", "请求异常"

    print(response.text)
    response_json = response.json()

def day_signing(token):
    latitude_bs4, longitude_bs4 = encrypt("39.782835", "116.572204")
    req = requests.post(
        url="https://api.xixunyun.com/signin_rsa?token={}&from=app&version="
            "{}&platform=android&entrance_year=0&graduate_year=0&school_id={}".format(
                token, "5.1.3", "885"),
        data={
            "address": "北京市通州区科创十四街5号靠近德为科技园区",
            "latitude": latitude_bs4,
            "remark": "0",
            "comment": "",
            "address_name": "德为科技园区",
            "change_sign_resource": 0,
            "longitude": longitude_bs4
        },
        headers={
            "Host": "api.xixunyun.com",
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept-Encoding": "gzip",
            "User-Agent": "okhttp/3.8.1"
        }
    )
    print(req.text)
    return req.json()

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
        "content": json.dumps(content)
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

def login(account,password):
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
        "school_id": "885",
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
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://www.xixunyun.com/",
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


def download_and_save_images(urls_str):
    """
    下载图片并保存到本地，返回保存路径列表

    Args:
        urls_str: 分号分隔的图片URL字符串

    Returns:
        List[str]: 成功保存的图片文件路径列表
    """
    if not urls_str:
        return []

    # 创建保存目录（如果不存在）
    save_dir = os.path.join(os.path.dirname(__file__), "downloaded_images")
    os.makedirs(save_dir, exist_ok=True)

    saved_paths = []
    fiels = download_images_to_bytes(urls_str)

    for file in fiels:
        try:
            # 生成随机文件名（保留原扩展名）
            filename = f"{uuid.uuid4().hex}.png"  # 使用UUID生成随机名
            save_path = os.path.join(save_dir, filename)

            # 保存文件
            with open(save_path, 'wb') as f:
                f.write(file)

            saved_paths.append(save_path)
            print(f"图片已保存到: {save_path}")

        except Exception as e:
            print(f"下载或保存失败: , 错误: {str(e)}")
            continue

    return saved_paths

if __name__ == "__main__":
    # 代理服务器信息
    # token = get_token("221782035", "013013ycY@", "885")
    # clock_report("f630be5327cb2f6027743da2517c9323", ReportTypeRange.DAY)
    # encoded_str = login("221721036", "Zjw143116.@")
    # base_info = get_student_base_info(encoded_str["token"])
    # print(base_info)
    urls_str = "https://longcm.oss-cn-beijing.aliyuncs.com/d95654c9a50a400cfb4dd568373636c3fab8b3ad84f27ba42cb6df2ba11822db.png;https://longcm.oss-cn-beijing.aliyuncs.com/bb184ad4b791e9462d05b6ad776b254bda90483708ba67e23d9fcf50ccf8a30f.png"
    files = download_and_save_images(urls_str)
    print(files)
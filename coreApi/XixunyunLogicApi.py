import base64
import calendar
import json
import logging

# 常量
import math
import os
import time
import uuid
from datetime import datetime, timedelta
from enum import Enum

import requests
import rsa
from Crypto.Cipher import PKCS1_v1_5
from Crypto.PublicKey import RSA

from coreApi.AiServiceClient import generate_xixunyun_article
from coreApi.FileUploadApi import download_images_to_bytes
from util.RequestProxy import ProxyConfigTool, redis_tool
from util.XixunyunConfig import XixunyunConfig
from util.XixunyunReportUtil import get_random_report_content

logger = logging.getLogger(__name__)

BASE_URL = "https://api.xixunyun.com"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://dingding.xixunyun.com/",
    "X-Requested-With": "XMLHttpRequest",
}
SUCCESS_CODE = 20000
TOKEN_EXPIRE_CODE = 40510

proxy_tool = ProxyConfigTool(redis_tool, "proxy_ip")


class UploadBusinessType(Enum):
    SIGN_IN = "signin"
    REPORT = "report"


class ClockInType(Enum):
    # 上班
    CLOCK_IN = 0
    # 下班
    CLOCK_OUT = 8


class ReportTypeRange(Enum):
    # 日报
    DAY = "day"
    # 周报
    WEEK = "week"
    # 月报
    MONTH = "month"
    # 总结
    SUMMARY = "summary"


class PythonJSEncrypt:
    def __init__(self, public_key_str):
        self.public_key = None
        if public_key_str:
            self.set_public_key(public_key_str)

    def set_public_key(self, public_key_str):
        """设置公钥"""
        # 添加标准的RSA公钥头尾（如果原始字符串没有）
        if not public_key_str.startswith('-----BEGIN PUBLIC KEY-----'):
            public_key_str = f"-----BEGIN PUBLIC KEY-----\n{public_key_str}\n-----END PUBLIC KEY-----"
        self.public_key = RSA.import_key(public_key_str)

    def encrypt(self, plaintext):
        """加密数据"""
        if not self.public_key:
            raise ValueError("Public key not set")
        cipher = PKCS1_v1_5.new(self.public_key)
        encrypted = cipher.encrypt(plaintext.encode('utf-8'))
        return base64.b64encode(encrypted).decode('utf-8')

class ClockInRequestParams:
    def __init__(self):
        self.token = None
        self.entrance_year = 0
        self.graduate_year = datetime.now().year
        self.school_id = None
        self.change_sign_resource = 0
        self.address = None
        self.remark = ClockInType.CLOCK_IN.value
        self.comment = ''
        self.longitude = None
        self.latitude = None
        self.platform = "H5"
        self.file = None
        self.province = None
        self.city = None
        self.district = None
        self.address_name = None
        self.key = "MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDlYsiV3DsG+t8OFMLyhdmG2P2J4GJwmwb1rKKcDZmTxEphPiYTeFIg4IFEiqDCATAPHs8UHypphZTK6LlzANyTzl9LjQS6BYVQk81LhQ29dxyrXgwkRw9RdWaMPtcXRD4h6ovx6FQjwQlBM5vaHaJOHhEorHOSyd/deTvcS+hRSQIDAQAB"
        self.encrypt = PythonJSEncrypt(self.key)

    def getRequestParams(self):
        return {
            "token": self.token,
            "school_id": self.school_id,
            "entrance_year": self.entrance_year,
            "graduate_year": self.graduate_year
        }

    def getRequestBody(self):
        t = self._bd_decrypt(self.latitude, self.longitude)
        return {
            "change_sign_resource": self.change_sign_resource,
            "address": self.address,
            "remark": self.remark,
            "longitude": self.encrypt.encrypt(str(t['lng'])),
            "latitude": self.encrypt.encrypt(str(t['lat'])),
            "platform": self.platform,
            "file": self.file,
            "province": self.province,
            "city": self.province,
            "district": self.district,
            "address_name": self.address_name
        }

    def _encrypt(self, latitude, longitude):
        # 纬度，经度
        # 要加密的经纬度数据
        # 设置公钥
        public_key_data = f"-----BEGIN PUBLIC KEY-----\n{self.key}\n-----END PUBLIC KEY-----"
        public_key = rsa.PublicKey.load_pkcs1_openssl_pem(public_key_data.encode('utf-8'))
        # 分别加密经度和纬度
        encrypted_longitude = rsa.encrypt(str(longitude).encode(), public_key)
        encrypted_latitude = rsa.encrypt(str(latitude).encode(), public_key)
        # 将加密后的数据转换为base64编码
        encrypted_longitude_base64 = base64.b64encode(encrypted_longitude)
        encrypted_latitude_base64 = base64.b64encode(encrypted_latitude)
        return encrypted_latitude_base64.decode('utf-8'), encrypted_longitude_base64.decode('utf-8')

    def _bd_decrypt(self, t, e):
        """
        百度坐标解密（bd09 -> wgs84）
        :param t: 经度（bd09）
        :param e: 纬度（bd09）
        :return: 解密后的经纬度字典 {'lat': 纬度, 'lng': 经度}
        """
        i = e - 0.0065
        n = t - 0.006
        r = 52.35987755982988  # 300° 弧度值
        s = math.sqrt(i * i + n * n) - 2e-5 * math.sin(n * r)
        o = math.atan2(n, i) - 3e-6 * math.cos(i * r)
        a = s * math.cos(o)
        l = s * math.sin(o)
        return {
            'lat': l,
            'lng': a
        }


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
    files = download_images_to_bytes(urls_str)

    for file in files:
        try:
            # 生成随机文件名（保留原扩展名）
            filename = f"{uuid.uuid4().hex}.png"  # 使用UUID生成随机名
            save_path = os.path.join(save_dir, filename)

            # 保存文件
            with open(save_path, 'wb') as f:
                f.write(file)
            saved_paths.append(save_path)

        except Exception as e:
            logger.error(f"下载或保存失败: , 错误: {str(e)}")
            continue

    return saved_paths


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


def get_report_type_text(report_type: ReportTypeRange):
    now = datetime.now()
    format_str = "%Y/%m/%d"
    if report_type == ReportTypeRange.DAY:
        return "日报"

    if report_type == ReportTypeRange.WEEK:
        return "周报"
    if report_type == ReportTypeRange.MONTH:
        return "月报"
    return ""


class XixunyClient:
    def __init__(self, config: XixunyunConfig, base_url=BASE_URL, headers=None):
        if headers is None:
            headers = HEADERS
        self.base_url = base_url
        self.headers = headers
        self.max_retries = 2
        self.config = config

    @classmethod
    def new_instance(cls, username: str, password: str, school_id: str, token: str = None, user_info: str = None):
        config = XixunyunConfig(username, password, school_id, token, user_info)
        return cls(config)

    def _post_request(self, url, query, body, formData, files, headers, retry_count=1):
        try:
            proxies = proxy_tool.get_proxy_config()
            logger.info(f"请求习讯云代理IP：{proxies}")
            response = requests.post(
                f"{self.base_url}{url}",
                headers={**headers, **HEADERS},
                json=body,
                timeout=20,
                proxies=proxies,
                params=query,
                data=formData,
                files=files
            )
            response.raise_for_status()
            rsp = response.json()
            if rsp.get("code") == SUCCESS_CODE:
                return rsp["data"]

            if rsp.get("code") == TOKEN_EXPIRE_CODE:
                wait_time = 1 * (2 ** retry_count)
                time.sleep(wait_time)
                logger.warning("Token失效，正在重新登录...")
                self.login()
                return self._post_request(url, query, body, formData, files, headers, retry_count + 1)
            raise ValueError(rsp.get("message", "未知错误"))
        except (requests.RequestException, ValueError) as e:
            proxy_tool.del_key()
            logger.error(e)
            if retry_count >= self.max_retries:
                raise ValueError(f"{str(e)}")

            wait_time = 1 * (2 ** retry_count)
            logger.warning(
                f"重试 {retry_count + 1}/{self.max_retries}，等待 {wait_time:.2f} 秒"
            )
            time.sleep(wait_time)
            return self._post_request(url, query, body, formData, files, headers, retry_count + 1)

    def _get_request(self, url, query, headers, retry_count=1):
        try:
            proxies = proxy_tool.get_proxy_config()
            logger.info(f"请求习讯云代理IP：{proxies}")
            response = requests.get(
                f"{BASE_URL}{url}",
                headers={**headers, **HEADERS},
                timeout=20,
                proxies=proxies,
                params=query
            )
            response.raise_for_status()
            rsp = response.json()
            if rsp.get("code") == SUCCESS_CODE:
                return rsp["data"]

            if rsp.get("code") == TOKEN_EXPIRE_CODE:
                wait_time = 1 * (2 ** retry_count)
                time.sleep(wait_time)
                logger.warning("Token失效，正在重新登录...")
                self.login()
                return self._get_request(url, query, headers, retry_count + 1)
            else:
                raise ValueError(rsp.get("message", "未知错误"))
        except (requests.RequestException, ValueError) as e:
            proxy_tool.del_key()
            logger.error(e)
            if retry_count >= self.max_retries:
                raise ValueError(f"{str(e)}")

            wait_time = 2 * retry_count
            logger.warning(
                f"重试 {retry_count + 1}/{self.max_retries}，等待 {wait_time:.2f} 秒"
            )
            time.sleep(wait_time)
            return self._get_request(url, query, headers, retry_count + 1)

    def login(self):
        url = "/login/admin"
        headers = {
            "Referer": "https://www.xixunyun.com/",
            "X-Requested-With": "XMLHttpRequest",
            "content-type": "application/x-www-form-urlencoded;charset=UTF-8"
        }
        form_data = {
            "j_data": encode_xiyun_login(self.config.username, self.config.password),
            "type": "web",
            "school_id": self.config.school_id,
            "alg": "en001"
        }
        logger.info(f"开始登入习讯云...")
        login_data = self._post_request(url, None, None, form_data, None, headers)
        self.config.set_login_info(login_data)
        time.sleep(3)
        self.get_student_base_info()
        logger.info("登入成功！")
        return self.config.get_user_info_all()

    def upload_image_from_url(self, image_url, business: UploadBusinessType):
        logger.info("开始上传图片...")
        url = "/file/form"
        headers = {
            "Accept-encoding": "gzip, deflate, br, zstd"
        }
        # 2. 上传图片到API
        params = {'token': self.config.token}
        save_paths = download_and_save_images(image_url)
        # 创建一个文件对象
        filename = save_paths[0].split('/')[-1]
        if not filename.lower().endswith(('.jpg', '.jpeg', '.png')):
            raise ValueError("只支持JPG和PNG格式的图片")
        content_type = 'image/png' if filename.lower().endswith('.png') else 'image/jpeg'
        data = {
            'input_name': (None, "addFile", None),
            'business': (None, business.value, None),
            'file': (filename, open(save_paths[0], 'rb'), content_type)
            # 'addFile': (filename, open(save_paths[0], 'rb'), content_type)
        }
        response = self._post_request(
            url,
            params,
            None,
            None,
            data,
            headers
        )
        uri = response.get("uri", None)
        logger.info(f"结束上传图片...{uri}")
        return uri

    def sign_in(self, request_params: ClockInRequestParams):
        url = "/signin_rsa"
        headers = {
            "Authorization": self.config.token
        }
        request_params.token = self.config.token
        request_params.school_id = self.config.school_id
        params = request_params.getRequestParams()
        data = request_params.getRequestBody()
        self._post_request(url, params, None, data, None, headers)

    def get_student_base_info(self):
        url = "/student/baseinfo/0"
        headers = {
            "authorization": self.config.token
        }
        params = {
            "token": self.config.token
        }
        info = self._get_request(url, params, headers)
        self.config.set_base_info(info)
        return info

    def clock_summary(self, start_date: str, end_date: str, file: str):
        logger.info("开始总结...")
        url = "/inresury/add"
        headers = {
            "authorization": self.config.token
        }
        params = {
            "token": self.config.token
        }
        system_prompt = (
            f"根据用户提供的信息撰写一篇文章，内容流畅且符合中文语法规范，"
            f"不得使用 Markdown 语法，字数不少于 300 字。"
            f"文章需与职位描述相关，并符合以下模板："
            f"\n\n标题：\n内容：xxxx\n\n结尾：\n\nxxxxxx\n\n"
            f"遇到问题：\n\nxxxxxx\n\n自我评价：\n\nxxxxxx"
        )
        job_info = {
            "job_address": self.config.get_base_info_value("address"),
            "company_name": self.config.get_base_info_value("company_name"),
            "job_name": self.config.get_base_info_value("job_name")
        }
        summary = generate_xixunyun_article("实习总结", job_info, 300, system_prompt)
        form_data = {
            "start": start_date,
            "end": end_date,
            "summary": summary,
            "file": file
        }
        self._post_request(url, params, None, form_data, None, headers)
        logger.info("结束总结...")

    def get_setting(self, report_type: ReportTypeRange):
        url = "/Reports/Setting"
        headers = {
            "Referer": "https://dingding.xixunyun.com/",
            "X-Requested-With": "XMLHttpRequest"
        }
        params = {
            "token": self.config.token,
            "business_type": report_type.value
        }
        return self._get_request(url, params, headers)

    def clock_report(self, report_type: ReportTypeRange, img_url):
        logger.info(f"开始提交{report_type.name}...")
        json_content = self.get_setting(report_type)
        url = "/Reports/StudentOperator"
        params = {
            "token": self.config.token
        }
        start_date, end_date = get_start_end_date(report_type)
        system_prompt = (
            f"根据用户提供的信息填充内容，内容流畅且符合中文语法规范，"
            f"不得使用 Markdown 语法，字数不少于 500 字。"
            f"文章需与职位描述相关，根据提供的json内容，填充content，填充完毕返回json字符串即可，以下是json字符串："
            f"{json.dumps(json_content)}"
        )
        job_info = {
            "job_address": self.config.get_base_info_value("address"),
            "company_name": self.config.get_base_info_value("company_name"),
            "job_name": self.config.get_base_info_value("job_name")
        }
        content = generate_xixunyun_article(get_report_type_text(report_type), job_info, 500, system_prompt)
        try:
            content = json.dumps(json.loads(content))
        except:
            # 如果大模型返回json串格式化失败，则使用兜底内置的报告内容
            report_content = get_random_report_content()
            json_content[0]["content"] = report_content[0]
            json_content[1]["content"] = report_content[1]
            json_content[2]["content"] = report_content[2]
            content = json.dumps(json_content)
            pass
        requestData = {
            "business_type": report_type.value,
            "start_date": start_date,
            "end_date": end_date,
            "content": json.dumps(json.loads(content)),
            "attachment": img_url
        }
        self._post_request(url, params, None, requestData, None, {})
        logger.info(f"结束提交{report_type.name}...")

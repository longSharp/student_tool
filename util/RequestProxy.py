import threading
from typing import Dict

import requests
from logger import logger

from util.RedisTool import RedisTool

proxy_url = None
retry = 3
retry_count = retry
check_url = "http://httpbin.org/ip"
# 青果代理 https://www.qg.net/user/proxyipResource
get_proxy = "https://share.proxy.qg.net/get?key=JWI06V3K&area_ex=150200&isp=0"
is_proxy = True
redis_tool = RedisTool(host='101.43.171.90', port=6740, password="kmjhmw@98")
lock = threading.Lock()


def get_proxy_config():
    if not is_proxy:
        return None
    global retry_count
    global proxy_url
    global retry
    if retry_count == 0:
        retry_count = retry
        proxy_url = None
        return None
    if proxy_url is None:
        try:
            proxy_url = get_new_ip()
        except Exception as ex:
            logger.error(f"[ERROR]获取代理ip[{proxy_url}]报错")
            logger.error(ex)
            proxy_url = None
            retry_count = retry
            return None
    proxies = {
        "http": f"http://{proxy_url}",
        "https": f"http://{proxy_url}",
    }
    try:
        resp = requests.get(check_url, proxies=proxies)
        logger.info(f"验证代理IP响应码:{resp.status_code}")
        logger.info(f"验证代理IP响应信息:{resp.text}")
        if resp.status_code == 200:
            retry_count = retry
            origin = resp.json()['origin']
            logger.info(f"请求验证返回的IP信息:{origin}")
            return proxies
        retry_count = retry_count - 1
        proxy_url = None
        return get_proxy_config()
    except Exception as ex:
        logger.error(f"[ERROR]验证代理ip报错")
        logger.error(ex)
        retry_count = retry_count - 1
        proxy_url = None
        return get_proxy_config()


def get_new_ip():
    # 获取新的代理ip
    response = requests.get(get_proxy)
    response.raise_for_status()
    rsp = response.json()
    if rsp['code'] != "SUCCESS" or len(rsp['data']) == 0:
        raise ValueError("获取代理ip失败")
    logger.info(f"代理IP：{rsp['data'][0]['server']}")
    return rsp['data'][0]['server']


class ProxyConfigTool:
    """
    代理IP配置工具类
    """

    def __init__(self, redis_client: RedisTool, key: str):
        """
        初始化工具

        :param redis_client: Redis客户端实例
        """
        self.redis = redis_client
        self.verify_url = "https://api.xixunyun.com/student/baseinfo/0"
        self.max_retries = 5
        self.retry_delay = 1  # 重试间隔(秒)
        self.ex = 4 * 60   # key过期时间
        self.key = key

    def verify_proxy(self, proxy_ip: str) -> bool:
        """
        验证代理IP是否可用

        :param proxy_ip: 代理IP地址
        :return: 是否可用
        """
        proxies = {
            "http": proxy_ip,
            "https": proxy_ip
        }
        try:
            response = requests.get(self.verify_url, proxies=proxies, timeout=100)
            if response.status_code == 200 or response.status_code == 403:
                logger.info(f"代理IP验证成功: {proxy_ip}")
                return True
        except Exception as e:
            logger.error(f"代理IP验证失败: {proxy_ip}, 错误: {e}")
        return False

    def get_proxy_config(self) -> Dict:
        """
        获取代理IP配置

        1. 首先尝试从Redis获取缓存的代理IP
        2. 如果没有则调用get_new_ip()获取新IP
        3. 验证IP可用性，最多重试5次

        :return: 可用的代理IP或None
        """
        # 1. 首先尝试从Redis获取
        cached_ip = self.redis.get(self.key)
        logger.info(f"从缓存获取代理IP:{cached_ip}")
        if cached_ip:
            return {
                "http": cached_ip,
                "https": cached_ip
            }
        with lock:
            # 2. 获取新IP并验证
            new_ip = None
            # for attempt in range(self.max_retries):
            attempt = 0
            while not new_ip:
                logger.info(f"尝试获取新代理IP (第{attempt + 1}次)...")
                attempt = attempt + 1
                try:
                    new_ip = get_new_ip()
                except Exception as e:
                    logger.error(f"获取代理IP失败,错误：{e}")
                    new_ip = None
                    pass

                if not new_ip:
                    continue

                if self.verify_proxy(new_ip):
                    # 验证成功，存入Redis并返回
                    self.redis.set(self.key, new_ip, ex=self.ex)
                    return {
                        "http": new_ip,
                        "https": new_ip
                    }
                new_ip = None
            logger.error("无法获取可用的代理IP")
            return {}

    def del_key(self):
        self.redis.delete(self.key)


if __name__ == '__main__':
    # 初始化代理配置工具
    proxy_tool = ProxyConfigTool(redis_tool)

    # 获取代理配置
    proxy_ip = proxy_tool.get_proxy_config()

    if proxy_ip:
        print("获取到的代理IP:", proxy_ip)
    else:
        print("未能获取有效的代理IP")
    # pass
import requests
from logger import logger

proxy_url = None
retry = 3
retry_count = retry
check_url = "http://httpbin.org/ip"
# 青果代理 https://www.qg.net/user/proxyipResource
get_proxy = "https://share.proxy.qg.net/get?key=JWI06V3K&area_ex=150200&isp=0"
is_proxy = True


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
    proxy_id = rsp['data'][0]['proxy_ip']
    logger.info(f'真实请求代理IP：{proxy_id}')
    return rsp['data'][0]['server']


if __name__ == '__main__':
    proxies = get_proxy_config()
    print(proxies)
    # pass
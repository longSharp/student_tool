import requests

get_proxy = "https://share.proxy.qg.net/get?key=JWI06V3K&area_ex=150200&isp=0"


def get_new_ip():
    # 获取新的代理ip
    response = requests.get(get_proxy)
    response.raise_for_status()
    rsp = response.json()
    if rsp['code'] != "SUCCESS" or len(rsp['data']) == 0:
        raise ValueError("获取代理ip失败")
    return rsp['data'][0]['server']


if __name__ == '__main__':
    new_ip = get_new_ip()
    proxies = {
        "http": new_ip,
        "https": new_ip
    }
    print(proxies)
    response = requests.get("https://api.moguding.net:9000/session/captcha/v1/get", proxies=proxies)
    print(f"请求响应：{response}")

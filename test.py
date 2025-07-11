import random

import requests
import rsa
import base64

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
        "platform": "2",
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
        'platform': '2',
        'mac': self["mac"],
        'password': self["password"],
        'system': '10',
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
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept-Encoding": "gzip",
        "User-Agent": "okhttp/3.8.1"
    }

    params = {
        "token": token,
        "from": "app",
        "version": "5.1.5",
        "platform": "android",
        "entrance_year": "0",
        "graduate_year": "0",
        "school_id": "885"
    }
    latitude_bs4, longitude_bs4 = encrypt("39.7828", "116.5722")
    data = {
        "address": "北京市通州区科创十四街5号靠近德为科技园区",
        "province": "北京市",
        "city": "通州区",
        "latitude": latitude_bs4,
        "remark": "0",
        "comment": "",
        "address_name": "德为科技园区",
        "change_sign_resource": "0",
        "longitude": longitude_bs4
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
                token, "5.1.5", "885"),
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

if __name__ == "__main__":
    # 代理服务器信息
    token = get_token("221782035", "013013ycY@", "885")
    get_qiandao(token)
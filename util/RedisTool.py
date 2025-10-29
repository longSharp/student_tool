import redis
import json
from typing import Union, Optional, Any


class RedisTool:
    """
    Redis工具类，封装常用Redis操作
    """

    def __init__(self, host: str = 'localhost', port: int = 6379,
                 password: str = None, db: int = 0,
                 decode_responses: bool = True):
        """
        初始化Redis连接

        :param host: Redis服务器地址
        :param port: Redis服务器端口
        :param password: Redis密码
        :param db: 数据库编号
        :param decode_responses: 是否自动解码响应
        """
        self.pool = redis.ConnectionPool(
            host=host,
            port=port,
            password=password,
            db=db,
            decode_responses=decode_responses
        )
        self.redis = redis.Redis(connection_pool=self.pool)

    def set(self, key: str, value: Any, ex: Optional[int] = None) -> bool:
        """
        设置键值对

        :param key: 键名
        :param value: 值
        :param ex: 过期时间(秒)
        :return: 是否设置成功
        """
        try:
            if isinstance(value, (dict, list, tuple)):
                value = json.dumps(value)
            return self.redis.set(key, value, ex=ex)
        except Exception as e:
            print(f"Redis set error: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取键对应的值

        :param key: 键名
        :param default: 默认值
        :return: 键对应的值或默认值
        """
        try:
            value = self.redis.get(key)
            if value is None:
                return default
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
        except Exception as e:
            print(f"Redis get error: {e}")
            return default

    def exists(self, key: str) -> bool:
        """
        判断键是否存在

        :param key: 键名
        :return: 是否存在
        """
        try:
            return self.redis.exists(key) == 1
        except Exception as e:
            print(f"Redis exists error: {e}")
            return False

    def expire(self, key: str, time: int) -> bool:
        """
        设置键的过期时间

        :param key: 键名
        :param time: 过期时间(秒)
        :return: 是否设置成功
        """
        try:
            return self.redis.expire(key, time)
        except Exception as e:
            print(f"Redis expire error: {e}")
            return False

    def delete(self, key: str) -> bool:
        """
        删除键

        :param key: 键名
        :return: 是否删除成功
        """
        try:
            return self.redis.delete(key) == 1
        except Exception as e:
            print(f"Redis delete error: {e}")
            return False

    def ttl(self, key: str) -> int:
        """
        获取键的剩余生存时间

        :param key: 键名
        :return: 剩余时间(秒), -2表示键不存在, -1表示键没有设置过期时间
        """
        try:
            return self.redis.ttl(key)
        except Exception as e:
            print(f"Redis ttl error: {e}")
            return -2

    def close(self) -> None:
        """
        关闭连接
        """
        self.redis.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# 使用示例
if __name__ == '__main__':
    # 初始化Redis工具
    redis_tool = RedisTool(host='101.43.171.90', port=6740, password="kmjhmw@98")

    # 设置键值对
    redis_tool.set('test_key', 'hello world')

    # 设置带过期时间的键值对
    redis_tool.set('temp_key', {'name': 'Alice', 'age': 25}, ex=60)

    # 获取值
    print(redis_tool.get('test_key'))  # 输出: hello world
    print(redis_tool.get('temp_key'))  # 输出: {'name': 'Alice', 'age': 25}

    # 判断键是否存在
    print(redis_tool.exists('test_key'))  # 输出: True
    print(redis_tool.exists('nonexistent_key'))  # 输出: False

    # 获取剩余生存时间
    print(redis_tool.ttl('temp_key'))  # 输出: 60 (或接近60的数字)

    # 删除键
    redis_tool.delete('test_key')
    print(redis_tool.exists('test_key'))  # 输出: False

    # 关闭连接
    redis_tool.close()
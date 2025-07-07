import time
from http import HTTPStatus
from dashscope import Application
from logger import logger
from llm.base_llm import BaseLLM
from llm.llm_util import clean_text


class AliDashScopeLLM(BaseLLM):
    def __init__(self, api_key, app_id):
        self.api_key = api_key
        self.app_id = app_id

    def llm_response_stream(self, text):
        start = time.perf_counter()
        try:
            response = Application.call(
                api_key=self.api_key,
                app_id=self.app_id,  # 替换为实际的应用 ID
                prompt=text,  # 替换为实际的应用输入
                stream=True,  # 是否流式输出，True：流式输出；False（默认值）: 非流式输出
                incremental_output=True,  # 是否增量输出，True：增量输出；False（默认值）: 非增量输出
                has_thoughts=False  # 是否返回思考过程，True：返回；False（默认值）: 不返回
            )
            result = ""
            first = True
            for chunk in response:
                if chunk.status_code != HTTPStatus.OK:
                    logger.warn(f'request_id={chunk.request_id}')
                    logger.warn(f'code={chunk.status_code}')
                    logger.warn(f'message={chunk.message}')
                    logger.warn(f'请参考文档：https://help.aliyun.com/zh/model-studio/developer-reference/error-code')
                    continue

                # 跳过空数据块
                if not chunk.output or (not chunk.output.thoughts and not chunk.output.text):
                    continue
                if chunk.output.text:
                    msg = clean_text(chunk.output.text)
                    lastpos = 0
                    if first:
                        end = time.perf_counter()
                        logger.info(f"dashscope llm Time to first chunk: {end - start}s")
                        first = False
                    for i, char in enumerate(msg):
                        if char in ",.!;:，。！？：；":
                            result = result + msg[lastpos:i + 1]
                            lastpos = i + 1
                            if len(result) > 1:
                                yield result
                                result = ""
                    result = result + msg[lastpos:]
            final_result = clean_text(result)
            if final_result:
                yield result
        except Exception as e:
            logger.error(f"请求DashScope报错：{e}")
            yield "请重试"

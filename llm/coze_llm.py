import time

from cozepy import Coze, TokenAuth, Message, ChatEventType, COZE_CN_BASE_URL
from logger import logger

from llm.base_llm import BaseLLM
from llm.llm_util import generate_random, clean_text


class CozeLLM(BaseLLM):
    def __init__(self, coze_api_token, bot_id, user_id=None):
        self.coze_api_token = coze_api_token
        self.bot_id = bot_id
        self.user_id = user_id
        self.coze = Coze(auth=TokenAuth(token=coze_api_token), base_url=COZE_CN_BASE_URL)

    def llm_response_stream(self, text, bot_id=None):
        start = time.perf_counter()
        user_id = self.user_id
        if user_id is None:
            user_id = str(generate_random(6))
        if bot_id is None:
            bot_id = self.bot_id
        result = ""
        first = True
        for event in self.coze.chat.stream(
                bot_id=bot_id,
                user_id=user_id,
                additional_messages=[
                    Message.build_user_question_text(text),
                ],
        ):
            if event.event == ChatEventType.CONVERSATION_MESSAGE_DELTA:
                msg = clean_text(event.message.content)
                lastpos = 0
                if first:
                    end = time.perf_counter()
                    logger.info(f"coze llm Time to first chunk: {end - start}s")
                    first = False
                for i, char in enumerate(msg):
                    if char in ",.!;:，。！？：；":
                        result = result + msg[lastpos:i + 1]
                        lastpos = i + 1
                        if len(result) > 1:
                            yield result
                            result = ""
                result = result + msg[lastpos:]
            if event.event == ChatEventType.CONVERSATION_CHAT_COMPLETED:
                print("token usage:", event.chat.usage.token_count)
        final_result = clean_text(result)
        if final_result:
            yield result

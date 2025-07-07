class BaseLLM:
    def llm_response_stream(self, text):
        pass

    def llm_response(self, text):
        res = self.llm_response_stream(text)
        res_text = ""
        for text in res:
            res_text = res_text + text
        return res_text

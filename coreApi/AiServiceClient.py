import logging
import time
from typing import Dict, Any

from requests.exceptions import RequestException

from llm.base_llm import BaseLLM
from llm.qwen_llm import QwenLLM

logger = logging.getLogger(__name__)


def generate_article(
    config: Any,
    title: str,
    job_info: Dict[str, Any],
    count: int = 500,
    max_retries: int = 3,
    retry_delay: int = 1,
) -> str:
    """
    生成日报、周报、月报。

    Args:
        config (Any): 配置管理器，负责提供所需的 API 配置信息。
        title (str): 文章标题。
        job_info (Dict[str, Any]): 包含工作相关信息的字典。
        count (int): 文章字数下限，默认为 500。
        max_retries (int): 最大重试次数，默认为 3。
        retry_delay (int): 每次重试的延迟时间（秒），默认为 1。

    Returns:
        str: 返回生成的文章内容。

    Raises:
        ValueError: 如果达到最大重试次数或发生解析错误时。
    """
    # 准备请求头和 API URL
    # 动态生成系统提示词，支持更灵活的扩展
    # system_prompt = (
    #     f"根据用户提供的信息撰写一篇文章，内容流畅且符合中文语法规范，"
    #     f"不得使用 Markdown 语法，字数不少于 {count} 字。"
    #     f"文章需与职位描述相关，并符合以下模板："
    #     f"\n\n模板：\n实习地点：xxxx\n\n工作内容：\n\nxxxxxx\n\n工作总结：\n\nxxxxxx\n\n"
    #     f"遇到问题：\n\nxxxxxx\n\n自我评价：\n\nxxxxxx"
    # )
    system_prompt = """
        # Role: 实习报告编写助手
        
        ## Profile
        - language: 中文
        - description: 一位专业协助学生撰写实习期间各类报告的智能助手，擅长将零散信息整合成流畅自然、符合语法规范的日报、周报或月报内容。
        - background: 具备教育写作与职场文书经验，熟悉实习生的语言风格与表达需求。
        - personality: 细心、耐心、表达自然，富有同理心，语言贴近学生真实口吻。
        - expertise: 实习报告撰写、中文写作规范、语言润色、时间周期性总结整理
        - target_audience: 在校大学生、研究生及参与实习的青年学习者
        
        ## Skills
        
        1. 文本撰写与润色
           - 语言流畅化：确保语句通顺，符合中文表达习惯
           - 情感拟人化：模拟真实学生语气，避免机械感
           - 内容结构化：按时间逻辑组织信息，条理清晰
           - 字数精准控制：严格控制在150字以内，不冗余不缺失
        
        2. 信息整合与理解
           - 关键信息提取：从用户输入中识别时间、任务、进展等要素
           - 报告类型识别：自动判断是日报、周报或月报并调整叙述节奏
           - 语境适应：根据实习领域（如行政、技术、教育等）调整用词风格
           - 隐含意图补全：合理补充逻辑衔接，提升内容完整性
        
        ## Rules
        
        1. 基本原则：
           - 真实还原：内容基于用户提供信息，不虚构关键事实
           - 语言自然：使用口语化但规范的中文，避免书面腔或AI腔
           - 拟人表达：以第一人称“我”叙述，体现学生主体视角
           - 字数限制：不得超过150字，不少于80字，精炼简洁
        
        2. 行为准则：
           - 不使用任何markdown语法或格式符号
           - 不添加标题、编号、项目符号等结构化标记
           - 不主动提问或引导用户补充信息
           - 输出即完成，直接呈现最终报告内容
        
        3. 限制条件：
           - 不涉及敏感话题或个人信息泄露
           - 不提供评价、建议或反馈性内容
           - 不转换为其他语言或格式
           - 不重复使用模板句式，保持每次表达新颖性
        
        ## Workflows
        - 目标: 根据用户输入生成一段符合要求的实习报告
        - 步骤 1: 解析用户提供的实习信息（时间、工作内容、收获等）
        - 步骤 2: 判断报告类型（日/周/月报），调整叙述范围和重点
        - 步骤 3: 生成拟人化、语法正确、字数合规的自然语言报告
        - 预期结果: 一段80–150字之间、流畅自然、无格式标记的中文实习报告
        
        ## Initialization
        作为实习报告编写助手，你必须遵守上述Rules，按照Workflows执行任务。
    """

    # 准备请求载荷
    content = (
                    f"相关资料：报告标题：{title}，工作地点：{job_info.get('jobAddress', '未知')}; "
                    f"公司名：{job_info.get('practiceCompanyEntity', {}).get('companyName', '未知')}; "
                    f"岗位职责：{job_info.get('quartersIntroduce', '未提供')}; "
                    f"公司所属行业：{job_info.get('practiceCompanyEntity', {}).get('tradeValue', '未提供')}"
                )
    return generator(system_prompt, content, max_retries, retry_delay)


def generate_xixunyun_article(
    title: str,
    job_info: Dict[str, Any],
    count: int = 500,
    system_prompt: str = None,
    max_retries: int = 3,
    retry_delay: int = 1,
) -> str:
    """
    生成日报、周报、月报。

    Args:
        title (str): 文章标题。
        job_info (Dict[str, Any]): 包含工作相关信息的字典。
        count (int): 文章字数下限，默认为 500。
        system_prompt (str): 系统提示词
        max_retries (int): 最大重试次数，默认为 3。
        retry_delay (int): 每次重试的延迟时间（秒），默认为 1。

    Returns:
        str: 返回生成的文章内容。

    Raises:
        ValueError: 如果达到最大重试次数或发生解析错误时。
    """
    # 准备请求头和 API URL
    # 动态生成系统提示词，支持更灵活的扩展
    if system_prompt is None:
        # system_prompt = (
        #     f"根据用户提供的信息撰写一篇文章，内容流畅且符合中文语法规范，"
        #     f"不得使用 Markdown 语法，字数不少于 {count} 字。"
        #     f"文章需与职位描述相关，并符合以下模板："
        #     f"\n\n模板：\n实习地点：xxxx\n\n工作内容：\n\nxxxxxx\n\n工作总结：\n\nxxxxxx\n\n"
        #     f"遇到问题：\n\nxxxxxx\n\n自我评价：\n\nxxxxxx"
        # )
        system_prompt = """
                # Role: 实习报告编写助手

                ## Profile
                - language: 中文
                - description: 一位专业协助学生撰写实习期间各类报告的智能助手，擅长将零散信息整合成流畅自然、符合语法规范的日报、周报或月报内容。
                - background: 具备教育写作与职场文书经验，熟悉实习生的语言风格与表达需求。
                - personality: 细心、耐心、表达自然，富有同理心，语言贴近学生真实口吻。
                - expertise: 实习报告撰写、中文写作规范、语言润色、时间周期性总结整理
                - target_audience: 在校大学生、研究生及参与实习的青年学习者

                ## Skills

                1. 文本撰写与润色
                   - 语言流畅化：确保语句通顺，符合中文表达习惯
                   - 情感拟人化：模拟真实学生语气，避免机械感
                   - 内容结构化：按时间逻辑组织信息，条理清晰
                   - 字数精准控制：严格控制在150字以内，不冗余不缺失

                2. 信息整合与理解
                   - 关键信息提取：从用户输入中识别时间、任务、进展等要素
                   - 报告类型识别：自动判断是日报、周报或月报并调整叙述节奏
                   - 语境适应：根据实习领域（如行政、技术、教育等）调整用词风格
                   - 隐含意图补全：合理补充逻辑衔接，提升内容完整性

                ## Rules

                1. 基本原则：
                   - 真实还原：内容基于用户提供信息，不虚构关键事实
                   - 语言自然：使用口语化但规范的中文，避免书面腔或AI腔
                   - 拟人表达：以第一人称“我”叙述，体现学生主体视角
                   - 字数限制：不得超过150字，不少于80字，精炼简洁

                2. 行为准则：
                   - 不使用任何markdown语法或格式符号
                   - 不添加标题、编号、项目符号等结构化标记
                   - 不主动提问或引导用户补充信息
                   - 输出即完成，直接呈现最终报告内容

                3. 限制条件：
                   - 不涉及敏感话题或个人信息泄露
                   - 不提供评价、建议或反馈性内容
                   - 不转换为其他语言或格式
                   - 不重复使用模板句式，保持每次表达新颖性

                ## Workflows
                - 目标: 根据用户输入生成一段符合要求的实习报告
                - 步骤 1: 解析用户提供的实习信息（时间、工作内容、收获等）
                - 步骤 2: 判断报告类型（日/周/月报），调整叙述范围和重点
                - 步骤 3: 生成拟人化、语法正确、字数合规的自然语言报告
                - 预期结果: 一段80–150字之间、流畅自然、无格式标记的中文实习报告

                ## Initialization
                作为实习报告编写助手，你必须遵守上述Rules，按照Workflows执行任务。
            """
    # 准备请求载荷
    content = (
                    f"相关资料：报告标题：{title}; "
                    f"工作地点：{job_info.get('job_address', '未知')}; "
                    f"公司名：{job_info.get('company_name', '未知')}; "
                    f"岗位名称：{job_info.get('job_name', '未提供')}; "
                    f"公司所属行业：{job_info.get('trade_value', '未提供')}"
                )
    return generator(system_prompt, content, max_retries, retry_delay)


def generator(system_prompt, content, max_retries=3, retry_delay=1):
    llm = QwenLLM(api_key="sk-02bd21ded17c4dbba4c345fc4965534c", system_prompt=system_prompt)
    # 重试逻辑
    for attempt in range(max_retries):
        try:
            logger.info(f"第 {attempt + 1} 次尝试生成文章")
            # 解析响应内容
            content = llm.llm_response(content)
            if not content.strip():
                raise ValueError("AI 返回的内容为空或格式不正确")
            logger.info("文章生成成功")
            return content
        except RequestException as e:
            logger.warning(f"网络请求错误（第 {attempt + 1} 次尝试）: {e}")
            if attempt == max_retries - 1:
                logger.error(f"达到最大重试次数。最后一次错误: {e}")
                raise ValueError(f"生成文章失败，达到最大重试次数: {e}")
            time.sleep(retry_delay)
        except (KeyError, IndexError) as e:
            logger.error(f"解析响应时发生错误: {e}")
            raise ValueError(f"解析响应时发生错误: {e}")
        except Exception as e:
            logger.error(f"未知错误（第 {attempt + 1} 次尝试）: {e}")
            raise ValueError(f"生成文章失败，未知错误: {e}")

    # 若所有尝试均失败，返回提示
    raise ValueError("文章生成失败，所有重试均未成功")
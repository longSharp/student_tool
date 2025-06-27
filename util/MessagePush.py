import logging
import random
from typing import Dict, List, Any
from collections import Counter
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
from email.utils import formataddr

import requests

logger = logging.getLogger(__name__)


class MessagePusher:
    STATUS_EMOJIS = {"success": "✅", "fail": "❌", "skip": "⏭️", "unknown": "❓"}

    def __init__(self, push_config: list):
        """
        初始化 MessagePusher 实例。

        Args:
            push_config (list): 配置列表。
        """
        self.push_config = push_config

    def push(self, results: List[Dict[str, Any]]) -> None:
        """
        推送消息。

        Args:
            results (List[Dict[str, Any]]): 任务执行结果列表。

        Returns:
            bool: 是否推送成功。
        """
        skip_count = sum(1 for result in results if result.get("status") == "skip")
        
        # 移除跳过所有任务不发送消息的逻辑
        # 即使全部跳过也需要发送通知
        success_count = sum(r.get("status") == "success" for r in results)
        
        # 根据不同情况生成不同的标题前缀emoji
        if skip_count == len(results):
            status_emoji = "⏭️"  # 全部跳过
            title = f"{status_emoji} 工学云报告 (全部任务已跳过)"
        elif success_count == len(results):
            status_emoji = "🎉"  # 全部成功
            title = f"{status_emoji} 工学云报告 ({success_count}/{len(results)})"
        else:
            status_emoji = "📊"  # 部分成功
            title = f"{status_emoji} 工学云报告 ({success_count}/{len(results)})"

        for service_config in self.push_config:
            if service_config.get("enabled", False):
                service_type = service_config["type"]
                try:
                    if service_type == "Server":
                        content = self._generate_markdown_message(results)
                        self._server_push(service_config, title, content)
                    elif service_type == "PushPlus":
                        content = self._generate_html_message(results)
                        self._pushplus_push(service_config, title, content)
                    elif service_type == "AnPush":
                        content = self._generate_markdown_message(results)
                        self._anpush_push(service_config, title, content)
                    elif service_type == "WxPusher":
                        content = self._generate_html_message(results)
                        self._wxpusher_push(service_config, title, content)
                    elif service_type == "SMTP":
                        content = self._generate_html_message(results)
                        self._smtp_push(service_config, title, content)
                    else:
                        logger.warning(f"不支持的推送服务类型: {service_type}")

                except Exception as e:
                    logger.error(f"{service_type} 消息推送失败: {str(e)}")
                    continue

    def _server_push(self, config: dict[str, Any], title: str, content: str):
        """Server酱 推送

        Args:
            config (dict[str, Any]): 配置
            title (str): 标题
            content (str): 内容
        """
        url = f'https://sctapi.ftqq.com/{config["sendKey"]}.send'
        data = {"title": title, "desp": content}
        
        # 打印请求的URL和请求内容
        # logger.info(f"请求URL: {url}")
        # logger.info(f"请求内容: {data}")

        rsp = requests.post(url, data=data).json()
        if rsp.get("code") == 0:
            logger.info("Server酱推送成功")
        else:
            raise Exception(rsp.get("message"))

    def _pushplus_push(self, config: dict[str, Any], title: str, content: str):
        """PushPlus 推送

        Args:
            config (dict[str, Any]): 配置
            title (str): 标题
            content (str): 内容
        """
        url = f'https://www.pushplus.plus/send/{config["token"]}'
        data = {"title": title, "content": content}
        
        # 打印请求的URL和请求内容
        # logger.info(f"请求URL: {url}")
        # logger.info(f"请求内容: {data}")

        rsp = requests.post(url, data=data).json()
        if rsp.get("code") == 200:
            logger.info("PushPlus推送成功")
        else:
            raise Exception(rsp.get("msg"))

    def _anpush_push(self, config: dict[str, Any], title: str, content: str):
        """
        AnPush 推送

        Args:
            config (dict[str, Any]): 配置
            title (str): 标题
            content (str): 内容
        """
        url = f'https://api.anpush.com/push/{config["token"]}'
        data = {
            "title": title,
            "content": content,
            "channel": config["channel"],
            "to": config["to"],
        }
        
        # 打印请求的URL和请求内容
        # logger.info(f"请求URL: {url}")
        # logger.info(f"请求内容: {data}")

        rsp = requests.post(url, data=data).json()
        if rsp.get("code") == 200:
            logger.info("AnPush推送成功")
        else:
            raise Exception(rsp.get("msg"))

    def _wxpusher_push(self, config: dict[str, Any], title: str, content: str):
        """
        使用 WxPusher 进行推送。

        Args:
            config (dict[str, Any]): 配置信息。
            title (str): 推送的标题。
            content (str): 推送的内容。
        """
        url = f"https://wxpusher.zjiecode.com/api/send/message/simple-push"
        data = {
            "content": content,
            "summary": title,
            "contentType": 2,
            "spt": config["spt"],
        }
        
        # 打印请求的URL和请求内容
        # logger.info(f"请求URL: {url}")
        # logger.info(f"请求内容: {data}")

        rsp = requests.post(url, json=data).json()
        if rsp.get("code") == 1000:
            logger.info("WxPusher推送成功")
        else:
            raise Exception(rsp.get("msg"))

    def _smtp_push(self, config: dict[str, Any], title: str, content: str):
        """
        SMTP 邮件推送。

        Args:
            config (dict[str, Any]): 配置。
            title (str): 标题。
            content (str): 内容。
        """
        msg = MIMEMultipart()
        msg["From"] = formataddr(
            (Header(config["from"], "utf-8").encode(), config["username"])
        )
        msg["To"] = Header(config["to"], "utf-8").encode()
        msg["Subject"] = Header(title, "utf-8").encode()

        # 添加邮件内容
        msg.attach(MIMEText(content, "html", "utf-8"))
        
        # 打印SMTP服务器信息
        logger.info(f"SMTP服务器: {config['host']}:{config['port']}")
        logger.info(f"发件人: {config['username']}")
        logger.info(f"收件人: {config['to']}")
        logger.info(f"邮件标题: {title}")

        with smtplib.SMTP_SSL(config["host"], config["port"]) as server:
            server.login(config["username"], config["password"])
            server.send_message(msg)
            logger.info(f"邮件已发送成功")
            server.quit()

    @staticmethod
    def _generate_markdown_message(results: List[Dict[str, Any]]) -> str:
        """
        生成 Markdown 格式的报告。

        Args:
            results (List[Dict[str, Any]]): 任务执行结果列表。

        Returns:
            str: Markdown 格式的消息。
        """
        message_parts = ["# 工学云任务执行报告\n\n"]

        # 任务执行统计
        status_counts = Counter(result.get("status", "unknown") for result in results)
        total_tasks = len(results)
        skip_count = status_counts['skip']

        message_parts.append("## 📊 执行统计\n\n")
        message_parts.append(f"- 总任务数：{total_tasks}\n")
        message_parts.append(f"- 成功：{status_counts['success']}\n")
        message_parts.append(f"- 失败：{status_counts['fail']}\n")
        message_parts.append(f"- 跳过：{status_counts['skip']}\n\n")
        
        # 当全部任务被跳过时，添加特别提示
        if skip_count == total_tasks:
            message_parts.append("## ⚠️ 特别提示\n\n")
            message_parts.append("**所有任务均被跳过，请检查以下可能原因：**\n\n")
            message_parts.append("1. 当前可能不在工作时间范围内\n")
            message_parts.append("2. 今日任务可能已经完成\n")
            message_parts.append("3. 配置文件中可能禁用了某些功能\n")
            message_parts.append("4. 可能存在网络连接问题\n\n")
            message_parts.append("请检查配置和日志以获取更多详细信息。\n\n")

        # 详细任务报告
        message_parts.append("## 📝 详细任务报告\n\n")

        for result in results:
            task_type = result.get("task_type", "未知任务")
            status = result.get("status", "unknown")
            status_emoji = MessagePusher.STATUS_EMOJIS.get(
                status, MessagePusher.STATUS_EMOJIS["unknown"]
            )

            message_parts.extend(
                [
                    f"### {status_emoji} {task_type}\n\n",
                    f"**状态**：{status}\n\n",
                    f"**结果**：{result.get('message', '无消息')}\n\n",
                ]
            )

            details = result.get("details")
            if status == "success" and isinstance(details, dict):
                message_parts.append("**详细信息**：\n\n")
                message_parts.extend(
                    f"- **{key}**：{value}\n" for key, value in details.items()
                )
                message_parts.append("\n")

            # 添加报告内容（如果有）
            if status == "success" and task_type in [
                "日报提交",
                "周报提交",
                "月报提交",
            ]:
                report_content = result.get("report_content", "")
                if report_content:
                    message_parts.extend(
                        [
                            f"**报告**：",
                            f"```\n{report_content}\n```\n"
                        ]
                    )
            
            # 对于跳过的任务，添加可能的原因说明
            if status == "skip":
                skip_reason = result.get("message", "未提供跳过原因")
                message_parts.append(f"**跳过原因**：{skip_reason}\n\n")

            message_parts.append("---\n\n")

        return "".join(message_parts)

    @staticmethod
    def _generate_html_message(results: List[Dict[str, Any]]) -> str:
        """
        生成美观的HTML格式报告。

        Args:
            results (List[Dict[str, Any]]): 任务执行结果列表。

        Returns:
            str: HTML格式的消息。
        """
        status_counts = Counter(result.get("status", "unknown") for result in results)
        total_tasks = len(results)
        skip_count = status_counts['skip']

        html = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>工学云任务执行报告</title><style>*{{margin:0;}}:root{{--bg-color:#f8f9fa;--text-color:#212529;--card-bg:#fff;--card-border:#dee2e6;--success-color:#28a745;--danger-color:#dc3545;--warning-color:#ffc107;--secondary-color:#6c757d}}@media(prefers-color-scheme:dark){{:root{{--bg-color:#343a40;--text-color:#f8f9fa;--card-bg:#495057;--card-border:#6c757d;--success-color:#5cb85c;--danger-color:#d9534f;--warning-color:#f0ad4e;--secondary-color:#a9a9a9}}}}body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;line-height:1.5;color:var(--text-color);background-color:var(--bg-color);margin:0;padding:20px;transition:background-color .3s}}h1,h2,h3{{margin-top:0}}h1{{text-align:center;margin-bottom:30px}}h2{{margin-bottom:20px}}.row{{display:flex;flex-wrap:wrap;margin:0 -15px}}.col{{flex:1;padding:0 15px;min-width:250px}}.card{{background-color:var(--card-bg);border:1px solid var(--card-border);border-radius:5px;padding:20px;margin-bottom:20px;transition:background-color .3s}}.card-title{{margin-top:0}}.text-center{{text-align:center}}.text-success{{color:var(--success-color)}}.text-danger{{color:var(--danger-color)}}.text-warning{{color:var(--warning-color)}}.text-secondary{{color:var(--secondary-color)}}.bg-light{{background-color:rgba(0,0,0,.05);border-radius:5px;padding:10px}}.report-preview{{font-style:italic;margin-top:10px}}.full-report{{display:none}}.show-report:checked+.full-report{{display:block}}pre{{white-space:pre-wrap;word-wrap:break-word;background-color:rgba(0,0,0,.05);padding:10px;border-radius:5px}}.alert{{padding:15px;border-radius:5px;margin-bottom:20px;border-left:4px solid}}@media(max-width:768px){{.row{{flex-direction:column}}}}</style></head><body><div class="container"><h1>工学云任务执行报告</h1><div class="row"><div class="col"><div class="card text-center"><h3 class="card-title">总任务数</h3><p class="card-text" style="font-size:2em">{total_tasks}</p></div></div><div class="col"><div class="card text-center"><h3 class="card-title">成功</h3><p class="card-text text-success" style="font-size:2em">{status_counts['success']}</p></div></div><div class="col"><div class="card text-center"><h3 class="card-title">失败</h3><p class="card-text text-danger" style="font-size:2em">{status_counts['fail']}</p></div></div><div class="col"><div class="card text-center"><h3 class="card-title">跳过</h3><p class="card-text text-warning" style="font-size:2em">{status_counts['skip']}</p></div></div></div>"""

        # 当全部任务被跳过时，添加特别提示
        if skip_count == total_tasks:
            html += """<div class="card" style="border-left:4px solid var(--warning-color)">
            <h3 class="card-title">⚠️ 特别提示</h3>
            <p><strong>所有任务均被跳过，请检查以下可能原因：</strong></p>
            <ul>
                <li>当前可能不在工作时间范围内</li>
                <li>今日任务可能已经完成</li>
                <li>配置文件中可能禁用了某些功能</li>
                <li>可能存在网络连接问题</li>
            </ul>
            <p>请检查配置和日志以获取更多详细信息。</p>
            </div>"""

        html += "<h2>详细任务报告</h2>"

        for result in results:
            task_type = result.get("task_type", "未知任务")
            status = result.get("status", "unknown")
            status_emoji = MessagePusher.STATUS_EMOJIS.get(
                status, MessagePusher.STATUS_EMOJIS["unknown"]
            )
            status_class = {
                "success": "text-success",
                "fail": "text-danger",
                "skip": "text-warning",
                "unknown": "text-secondary",
            }.get(status, "text-secondary")

            html += f"""<div class="card"><h3 class="card-title">{status_emoji} {task_type}</h3><p><strong>状态：</strong><span class="{status_class}">{status}</span></p><p><strong>结果：</strong>{result.get('message', '无消息')}</p>"""

            details = result.get("details")
            if status == "success" and isinstance(details, dict):
                html += '<div class="bg-light"><h4>详细信息</h4>'
                for key, value in details.items():
                    html += f"<p><strong>{key}：</strong>{value}</p>"
                html += "</div>"

            if status == "success" and task_type in [
                "日报提交",
                "周报提交",
                "月报提交",
            ]:
                report_content = result.get("report_content", "")
                if report_content:
                    preview = (
                        f"{report_content[:50]}..."
                        if len(report_content) > 50
                        else report_content
                    )
                    html += f"""<div class="report-preview"><details><summary><strong>报告预览：</strong>{preview}</summary><div class="full-report"><pre>{report_content}</pre></div></details></div>"""
            
            # 对于跳过的任务，添加可能的原因说明
            if status == "skip":
                skip_reason = result.get("message", "未提供跳过原因")
                html += f"""<div class="bg-light" style="border-left:4px solid var(--warning-color)"><h4>跳过原因</h4><p>{skip_reason}</p></div>"""

            html += "</div>"

        html += """</div></body></html>"""

        return html

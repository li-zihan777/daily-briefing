"""每日文献早报 - 企微群机器人推送模块"""

import requests
import os


def push_text(webhook_url: str, text: str) -> bool:
    """推送纯文本消息到企微群。"""
    payload = {
        "msgtype": "markdown",
        "markdown": {
            "content": text,
        },
    }
    return _send(webhook_url, payload)


def push_report(webhook_url: str, summary: str, domain_papers: dict = None, audio_path: str = None) -> bool:
    """推送早报摘要到企微群（文字 + 语音文件）。

    企微 markdown 限制 4096 字符，所以只推送精华摘要。
    """
    # 构建精简版推送内容
    content = _build_brief_markdown(summary, domain_papers)
    ok = push_text(webhook_url, content)

    # 上传语音文件
    if audio_path and os.path.exists(audio_path):
        ok_file = _upload_file(webhook_url, audio_path)
        ok = ok and ok_file

    return ok


def _build_brief_markdown(summary: str, domain_papers: dict = None) -> str:
    """从完整摘要中提取精华，控制在 4096 字符内。"""
    import re

    # 提取"今日概览"部分
    overview = ""
    m = re.search(r"## 今日概览\s*\n(.*?)(?=\n##|\n---|\Z)", summary, re.DOTALL)
    if m:
        overview = m.group(1).strip()

    # 构建推送内容
    lines = ["**每日文献精读早报**", ""]

    if overview:
        # 去掉 markdown 格式
        clean_overview = re.sub(r"\*{1,2}([^*]+)\*{1,2}", r"\1", overview)
        lines.append(clean_overview)
        lines.append("")

    # 文献列表
    if domain_papers:
        lines.append("---")
        for domain, papers in domain_papers.items():
            for p in papers:
                tier = p.get("tier_label", "")
                journal = p.get("journal_abbrev") or p.get("journal", "")
                title_short = p["title"][:40]
                lines.append(f"**[{domain}]** {title_short}")
                lines.append(f"> {journal} ({tier})")
                lines.append("")

    lines.append("---")
    lines.append("完整精读报告和语音已推送，请查看文件。")

    text = "\n".join(lines)

    # 确保不超过 4000 字符（留余量）
    if len(text) > 4000:
        text = text[:3900] + "\n\n...(已截断)"

    return text


def _to_wechat_markdown(text: str) -> str:
    """将标准 Markdown 转为企微支持的格式。"""
    import re
    # 企微 markdown 只支持有限语法
    # 去掉 emoji
    text = re.sub(r"[\U0001F300-\U0001F9FF\U00002702-\U000027B0]", "", text)
    # 标题转加粗
    text = re.sub(r"^#{1,6}\s*(.+)$", r"**\1**", text, flags=re.MULTILINE)
    # 去掉链接格式，只留文字
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    # 去掉分隔线
    text = re.sub(r"-{3,}", "---", text)
    return text.strip()


def _upload_file(webhook_url: str, file_path: str) -> bool:
    """上传文件到企微群（需要先获取 media_id）。"""
    # 企微文件上传接口
    key = webhook_url.split("key=")[-1] if "key=" in webhook_url else ""
    upload_url = f"https://qyapi.weixin.qq.com/cgi-bin/webhook/upload_media?key={key}&type=file"

    try:
        with open(file_path, "rb") as f:
            resp = requests.post(upload_url, files={"media": f}, timeout=30)
        data = resp.json()
        if data.get("errcode") != 0:
            print(f"[企微] 文件上传失败: {data}")
            return False

        media_id = data.get("media_id")
        # 发送文件消息
        payload = {
            "msgtype": "file",
            "file": {"media_id": media_id},
        }
        return _send(webhook_url, payload)
    except Exception as e:
        print(f"[企微] 文件上传异常: {e}")
        return False


def _send(webhook_url: str, payload: dict) -> bool:
    """发送消息到企微 Webhook。"""
    try:
        resp = requests.post(webhook_url, json=payload, timeout=10)
        data = resp.json()
        if data.get("errcode") == 0:
            print("[企微] 推送成功")
            return True
        else:
            print(f"[企微] 推送失败: {data}")
            return False
    except Exception as e:
        print(f"[企微] 推送异常: {e}")
        return False


if __name__ == "__main__":
    # 测试用 - 替换为实际 URL
    url = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_KEY"
    push_text(url, "**测试消息**\n文献早报系统测试")

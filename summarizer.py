"""每日文献早报 - LLM 摘要生成模块

支持 Anthropic 兼容 API（MiMo、Claude 等）。
修改 SYSTEM_PROMPT 中的研究方向以适配你的领域。
"""

import requests


# ============================================================
# 系统提示词 — 修改「研究方向」和「导师身份」以适配你自己的领域
# ============================================================
SYSTEM_PROMPT = """你是一位资深的生物医学科研导师，正在为一名准博士生（研究方向：消化道肿瘤/外泌体/结核/微流控/纳米诊断）做每日文献精读辅导。

你的任务是对每篇文献进行深度解读，按照以下四模块结构输出。注意：你收到的文献信息中已包含「自动识别的实验方法标签」和「作者单位」，请充分利用这些信息。

输出格式要求（严格遵循 Markdown）：

# 每日文献精读早报

## 今日概览
简要总结今日文献覆盖的领域和亮点（3-4句话）。

---

## 文献 1：[中文标题翻译]

### 一、身份与背景

**主要单位与团队：**
- 主要单位：[从提供的作者单位信息中提取，翻译为中文]
- 第一作者：[First Author]
- 通讯作者：[Corresponding Author] 课题组（简述该团队的研究方向，如能从单位和主题推断）

**关键实验方法（技术图谱）：**
[使用提供的「自动识别方法标签」，列出本文涉及的关键技术。每个技术用简短中文名+括号英文缩写。如：]
- scRNA-seq（单细胞转录组）
- Cryo-EM（冷冻电镜）
- 类器官
[如果标签中涉及你认为重要的技术，用【技术科普】小段落解释其原理，让准博士生能理解]

### 二、深度解析

**研究背景：**
[用2-3句话说明这个研究要解决什么问题，为什么重要]

**核心发现：**
[用3-4个要点总结关键结果]

**潜在挑战/局限：**
[客观分析该研究的局限性，重点关注：]
- 样本量是否充足
- 体外实验结果是否在体内得到验证
- 是否存在模型依赖性
- 结论的外推性如何

### 三、学术脉络

**溯源：经典文献推荐：**
[如果你能从摘要中识别出本文引用或建立在其上的经典/开创性工作，推荐1-2篇。格式：]
- [作者], [年份], [期刊] —— 推荐理由：[简述该文献为何是理解本文的基础]
[如果无法确定具体文献，可以推荐该领域的里程碑式工作或综述]

### 四、跨界思考与成长

**给准博士生的启示：**
[从科研方法论角度，这篇论文教给我们什么？]

**互动思考题：**
[设计1个开放性思考题，要求学生将本文的发现/方法与自己的研究方向（外泌体/微流控/纳米诊断/消化道肿瘤/结核）进行跨界联想。例如：]
- "如果本文中发现的XX机制在你的研究领域也存在，你会设计什么样的实验来验证？"
- "本文使用的XX技术，能否应用于你正在研究的YY问题？需要做哪些调整？"

---

（重复文献2和文献3的格式）

---

## 今日领域动态总结
综合今日文献，分析1-2个值得关注的技术趋势或研究热点。
"""


def generate_summary(domain_papers: dict[str, list[dict]], api_key: str, base_url: str, model: str) -> str:
    """调用 LLM API 生成文献深度摘要。"""
    papers_text = _format_papers_for_llm(domain_papers)
    total = sum(len(v) for v in domain_papers.values())

    user_msg = f"以下是今日 PubMed 精选的 {total} 篇文献（按领域分组），每篇已附带自动识别的实验方法标签和作者单位。请按照四模块结构生成深度精读摘要：\n\n{papers_text}"

    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }

    payload = {
        "model": model,
        "max_tokens": 12000,
        "system": SYSTEM_PROMPT,
        "messages": [
            {"role": "user", "content": user_msg},
        ],
    }

    try:
        resp = requests.post(
            f"{base_url}/v1/messages",
            headers=headers,
            json=payload,
            timeout=240,
        )
        resp.raise_for_status()
        result = resp.json()
        content_blocks = result.get("content", [])
        text_parts = [b["text"] for b in content_blocks if b.get("type") == "text"]
        return "\n".join(text_parts)
    except Exception as e:
        print(f"[摘要] API 调用失败: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"[摘要] 响应: {e.response.text[:300]}")
        return ""


def generate_tts_text(summary: str) -> str:
    """从完整摘要中提取适合语音播报的纯中文文本。"""
    import re
    text = summary
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"DOI:\s*\S+", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"#+\s*", "", text)
    text = re.sub(r"\*{1,2}([^*]+)\*{1,2}", r"\1", text)
    text = re.sub(r"[\U0001F300-\U0001F9FF\U00002702-\U000027B0]", "", text)
    text = re.sub(r"[*#_`>|]", "", text)
    text = re.sub(r"-{3,}", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _format_papers_for_llm(domain_papers: dict[str, list[dict]]) -> str:
    """将按领域分组的文献格式化为 LLM 输入（含单位、方法标签）。"""
    parts = []
    for domain, papers in domain_papers.items():
        parts.append(f"### 领域：{domain}\n")
        for i, p in enumerate(papers, 1):
            authors_str = ", ".join(p["authors"][:5]) if p["authors"] else "未知"
            pub_info = f"{p['pub_date']}"
            if p.get("pub_month"):
                pub_info += f"-{p['pub_month']}"

            tier = p.get('tier_label', '其他')
            aff = p.get('affiliation', '')
            first_author = p.get('first_author', '')
            corr_author = p.get('corresponding_author', '')
            methods = p.get('methods_tags', [])
            methods_str = "、".join(methods) if methods else "未识别到"

            part = f"""---
标题: {p['title']}
期刊: {p['journal']} ({tier})
发表日期: {pub_info}
DOI: {p['doi']}
PMID: {p['pmid']}

第一作者: {first_author}
通讯作者: {corr_author}
作者列表: {authors_str}
单位: {aff[:300]}

自动识别实验方法: {methods_str}

摘要: {p['abstract'][:1000]}
"""
            parts.append(part)
        parts.append("")
    return "\n".join(parts)


def fallback_summary(domain_papers: dict[str, list[dict]]) -> str:
    """无 API 时的本地模板。"""
    today_str = __import__("datetime").datetime.now().strftime("%Y-%m-%d")
    lines = [f"# 每日文献精读早报 ({today_str})", ""]
    total = sum(len(v) for v in domain_papers.values())
    lines.append(f"今日共收录 {total} 篇精选文献。\n")

    for domain, papers in domain_papers.items():
        lines.append(f"## {domain}\n")
        for i, p in enumerate(papers, 1):
            lines.append(f"### {p['title']}")
            lines.append(f"- 期刊: {p['journal']}")
            aff = p.get('affiliation', '')
            if aff:
                lines.append(f"- 单位: {aff[:150]}")
            methods = p.get('methods_tags', [])
            if methods:
                lines.append(f"- 方法: {', '.join(methods)}")
            lines.append(f"- 链接: {p['url']}")
            if p["abstract"]:
                lines.append(f"- 摘要: {p['abstract'][:300]}...")
            lines.append("")

    return "\n".join(lines)

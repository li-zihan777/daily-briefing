"""每日文献早报 - Obsidian 知识库输出模块

将每日早报输出为 Obsidian 友好的 Markdown 文件，包含：
- 日期笔记（每日早报）
- 文献笔记（单篇精读）
- 双链 [[]] 和标签 #tag
- 领域索引页
"""

import os
import re
from datetime import datetime


def export_to_obsidian(
    summary: str,
    domain_papers: dict[str, list[dict]],
    obsidian_vault: str,
    date_str: str = None,
) -> dict[str, str]:
    """导出早报到 Obsidian Vault。

    Args:
        summary: MiMo 生成的完整摘要
        domain_papers: {领域: [文献列表]}
        obsidian_vault: Obsidian Vault 根目录
        date_str: 日期字符串，默认今天

    Returns:
        {文件类型: 文件路径}
    """
    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")

    # 创建目录结构
    daily_dir = os.path.join(obsidian_vault, "文献早报", "每日")
    papers_dir = os.path.join(obsidian_vault, "文献早报", "文献")
    domains_dir = os.path.join(obsidian_vault, "文献早报", "领域")
    os.makedirs(daily_dir, exist_ok=True)
    os.makedirs(papers_dir, exist_ok=True)
    os.makedirs(domains_dir, exist_ok=True)

    paths = {}

    # 1. 生成每日早报笔记
    daily_path = os.path.join(daily_dir, f"{date_str} 早报.md")
    daily_content = _build_daily_note(summary, domain_papers, date_str)
    with open(daily_path, "w", encoding="utf-8") as f:
        f.write(daily_content)
    paths["daily"] = daily_path

    # 2. 生成单篇文献笔记
    for domain, papers in domain_papers.items():
        for paper in papers:
            paper_path = os.path.join(papers_dir, f"{paper['pmid']}.md")
            paper_content = _build_paper_note(paper, domain, date_str)
            with open(paper_path, "w", encoding="utf-8") as f:
                f.write(paper_content)
            paths[f"paper_{paper['pmid']}"] = paper_path

    # 3. 更新领域索引
    for domain in domain_papers:
        index_path = os.path.join(domains_dir, f"{domain}.md")
        _update_domain_index(index_path, domain, domain_papers[domain], date_str)
        paths[f"domain_{domain}"] = index_path

    print(f"[Obsidian] 已导出到 {obsidian_vault}/文献早报/")
    return paths


def _build_daily_note(summary: str, domain_papers: dict, date_str: str) -> str:
    """构建每日早报笔记。"""
    lines = [
        "---",
        f"date: {date_str}",
        "type: 文献早报",
        "tags:",
        "  - 文献早报",
        "  - 每日学习",
    ]

    # 添加领域标签
    for domain in domain_papers:
        lines.append(f"  - {domain}")
    lines.append("---")
    lines.append("")

    lines.append(f"# {date_str} 每日文献精读早报")
    lines.append("")

    # 文献链接列表
    lines.append("## 今日文献\n")
    for domain, papers in domain_papers.items():
        lines.append(f"### {domain}\n")
        for p in papers:
            title_short = p["title"][:50]
            lines.append(f"- [[{p['pmid']}|{title_short}]]")
            lines.append(f"  - 期刊: {p['journal']} ({p.get('tier_label', '')})")
        lines.append("")

    # 完整摘要
    lines.append("## 精读详情\n")
    lines.append(summary)

    return "\n".join(lines)


def _build_paper_note(paper: dict, domain: str, date_str: str) -> str:
    """构建单篇文献笔记。"""
    authors = ", ".join(paper["authors"][:5]) if paper["authors"] else "未知"
    tier = paper.get("tier_label", "")

    lines = [
        "---",
        f"pmid: {paper['pmid']}",
        f"doi: {paper.get('doi', '')}",
        f"date: {date_str}",
        f"journal: {paper['journal']}",
        f"tier: {tier}",
        "type: 文献",
        "tags:",
        "  - 文献",
        f"  - {domain}",
    ]

    # 自动标签
    if "exosome" in paper["title"].lower() or "extracellular vesicle" in paper["title"].lower():
        lines.append("  - 外泌体")
    if "cancer" in paper["title"].lower() or "tumor" in paper["title"].lower():
        lines.append("  - 肿瘤")
    if "tuberculosis" in paper["title"].lower():
        lines.append("  - 结核")
    if "microfluid" in paper["title"].lower():
        lines.append("  - 微流控")
    if "nano" in paper["title"].lower():
        lines.append("  - 纳米")

    lines.append("---")
    lines.append("")

    lines.append(f"# {paper['title']}")
    lines.append("")

    lines.append("## 基本信息\n")
    lines.append(f"- **期刊**: {paper['journal']} ({tier})")
    lines.append(f"- **作者**: {authors}")
    lines.append(f"- **日期**: {paper.get('pub_date', '')}-{paper.get('pub_month', '')}")
    lines.append(f"- **DOI**: {paper.get('doi', '')}")
    lines.append(f"- **PubMed**: [{paper['url']}]({paper['url']})")
    lines.append(f"- **领域**: [[{domain}]]")
    lines.append(f"- **早报**: [[{date_str} 早报]]")
    lines.append("")

    lines.append("## 摘要\n")
    lines.append(paper.get("abstract", "无摘要"))
    lines.append("")

    lines.append("## 笔记\n")
    lines.append("（在此添加你的阅读笔记和思考）")
    lines.append("")

    return "\n".join(lines)


def _update_domain_index(index_path: str, domain: str, papers: list, date_str: str):
    """更新领域索引页（追加新文献）。"""
    # 读取已有内容
    existing = ""
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            existing = f.read()

    if not existing:
        existing = "\n".join([
            "---",
            f"type: 领域索引",
            "tags:",
            f"  - {domain}",
            "---",
            "",
            f"# {domain} 文献索引",
            "",
        ])

    # 追加新文献
    new_lines = [f"\n## {date_str}\n"]
    for p in papers:
        title_short = p["title"][:50]
        new_lines.append(f"- [[{p['pmid']}|{title_short}]] — {p['journal']}")
    new_lines.append("")

    content = existing + "\n".join(new_lines)
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(content)


if __name__ == "__main__":
    test_papers = {
        "外泌体": [{
            "pmid": "12345", "title": "Exosome-based liquid biopsy",
            "abstract": "Test abstract...", "authors": ["Zhang W"],
            "journal": "Nature Methods", "journal_abbrev": "Nat Methods",
            "doi": "10.1038/test", "pub_date": "2026", "pub_month": "05",
            "pub_day": "15", "tier_label": "CNS子刊",
            "url": "https://pubmed.ncbi.nlm.nih.gov/12345/",
        }],
    }
    export_to_obsidian("测试摘要", test_papers, "/tmp/test_obsidian")

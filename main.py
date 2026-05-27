#!/usr/bin/env python3
"""每日文献早报 - 主程序"""

import os
import asyncio
from datetime import datetime

from config import (
    LLM_API_KEY, LLM_BASE_URL, LLM_MODEL,
    TTS_VOICE, TTS_RATE, OUTPUT_DIR,
    WECHAT_WEBHOOK_URL, OBSIDIAN_VAULT,
)
from pubmed_fetcher import fetch_daily_papers, save_read_papers
from summarizer import generate_summary, generate_tts_text, fallback_summary
from tts_generator import generate_tts
from wechat_push import push_report
from obsidian_export import export_to_obsidian


def main():
    today = datetime.now().strftime("%Y-%m-%d")
    print(f"{'='*50}")
    print(f"  每日文献精读早报 - {today}")
    print(f"{'='*50}\n")

    # 创建日期文件夹
    day_dir = os.path.join(OUTPUT_DIR, today)
    os.makedirs(day_dir, exist_ok=True)

    # Step 1: 按领域抓取文献（每天3篇，CNS优先，排除已读）
    print("[1/4] 正在从 PubMed 抓取文献...")
    domain_papers = fetch_daily_papers(total=3, output_dir=OUTPUT_DIR)

    total = sum(len(v) for v in domain_papers.values())
    if total == 0:
        print("\n近30天无新文献，流程结束。")
        return

    print(f"\n  共精选 {total} 篇文献\n")

    # Step 2: 生成深度摘要
    print("[2/4] 正在生成文献精读摘要...")
    if LLM_API_KEY and LLM_BASE_URL:
        summary = generate_summary(domain_papers, LLM_API_KEY, LLM_BASE_URL, LLM_MODEL)
        if not summary:
            print("  API 调用失败，使用本地模板")
            summary = fallback_summary(domain_papers)
    else:
        print("  未配置 API，使用本地模板")
        summary = fallback_summary(domain_papers)

    # 保存简报
    report_path = os.path.join(day_dir, f"report_{today}.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(summary)
    print(f"  简报已保存: {report_path}")

    # 打印简报
    print(f"\n{'='*50}")
    print(summary)
    print(f"{'='*50}")

    # Step 3: 生成语音
    print(f"\n[3/4] 正在生成语音播报...")
    audio_path = os.path.join(day_dir, f"report_{today}.mp3")
    try:
        tts_text = generate_tts_text(summary)
        if not tts_text:
            print("  语音文本为空，跳过")
            audio_path = None
        else:
            tts_text_path = os.path.join(day_dir, f"tts_text_{today}.txt")
            with open(tts_text_path, "w", encoding="utf-8") as f:
                f.write(tts_text)
            asyncio.run(generate_tts(tts_text, audio_path, voice=TTS_VOICE, rate=TTS_RATE))
    except Exception as e:
        print(f"  语音生成失败: {e}")
        audio_path = None

    # Step 4: 推送与导出
    print(f"\n[4/4] 正在推送与导出...")

    # 企微推送
    if WECHAT_WEBHOOK_URL:
        push_report(WECHAT_WEBHOOK_URL, summary, domain_papers, audio_path)
    else:
        print("  [企微] 未配置 Webhook，跳过推送")

    # Obsidian 导出
    if OBSIDIAN_VAULT:
        paths = export_to_obsidian(summary, domain_papers, OBSIDIAN_VAULT, today)
        print(f"  [Obsidian] 已导出 {len(paths)} 个文件")
    else:
        print("  [Obsidian] 未配置 Vault 路径，跳过导出")

    # 记录已读文献（避免明天重复推荐）
    new_pmids = [p["pmid"] for papers in domain_papers.values() for p in papers]
    save_read_papers(new_pmids, OUTPUT_DIR)

    # 汇总
    print(f"\n{'='*50}")
    print(f"  早报生成完成!")
    print(f"  输出目录: {day_dir}")
    print(f"  简报: report_{today}.md")
    if audio_path:
        print(f"  语音: report_{today}.mp3")
    print(f"  文献数: {total} 篇")
    for domain, papers in domain_papers.items():
        journals = ", ".join(f"{p['journal_abbrev']}({p.get('tier_label','')})" for p in papers)
        print(f"    {domain}: {journals}")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()

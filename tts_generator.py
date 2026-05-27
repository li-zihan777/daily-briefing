"""每日文献早报 - 语音生成模块 (edge-tts)"""

import asyncio
import re
import tempfile
import os
import edge_tts

_CHUNK_SIZE = 1500


async def generate_tts(text: str, output_path: str, voice: str = "zh-CN-YunxiNeural", rate: str = "+0%") -> str:
    """将文本转为语音文件（支持长文本分段合成）。"""
    clean_text = _clean_for_tts(text)

    if not clean_text:
        raise ValueError("清理后文本为空，无法生成语音")

    chunks = _split_text(clean_text, _CHUNK_SIZE)
    print(f"[TTS] 文本长度 {len(clean_text)}，分为 {len(chunks)} 段合成")

    if len(chunks) == 1:
        communicate = edge_tts.Communicate(chunks[0], voice, rate=rate)
        await communicate.save(output_path)
    else:
        tmp_files = []
        for i, chunk in enumerate(chunks):
            if not chunk.strip():
                continue
            tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
            tmp_path = tmp.name
            tmp.close()
            try:
                communicate = edge_tts.Communicate(chunk, voice, rate=rate)
                await communicate.save(tmp_path)
                tmp_files.append(tmp_path)
                print(f"  段 {i+1}/{len(chunks)} 完成 ({len(chunk)}字)")
            except Exception as e:
                print(f"  段 {i+1} 失败: {e}")
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)

        if not tmp_files:
            raise RuntimeError("所有分段均合成失败")

        with open(output_path, "wb") as outf:
            for tmp in tmp_files:
                with open(tmp, "rb") as inf:
                    outf.write(inf.read())
                os.unlink(tmp)

    size_kb = os.path.getsize(output_path) / 1024
    print(f"[TTS] 语音已生成: {output_path} ({size_kb:.0f} KB)")
    return output_path


def _split_text(text: str, max_len: int) -> list[str]:
    """按句号/换行分割文本。"""
    sentences = re.split(r"(?<=[。！？\n])", text)
    chunks, current = [], ""
    for s in sentences:
        if len(current) + len(s) > max_len and current:
            chunks.append(current.strip())
            current = s
        else:
            current += s
    if current.strip():
        chunks.append(current.strip())
    return chunks


def _clean_for_tts(text: str) -> str:
    """清理 markdown/emoji/URL，保留纯中文文本用于语音。"""
    text = re.sub(r"#+\s*", "", text)
    text = re.sub(r"\*{1,2}([^*]+)\*{1,2}", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[\U0001F300-\U0001F9FF\U00002702-\U000027B0\U0001FA00-\U0001FA6F\U0001FA70-\U0001FAFF]", "", text)
    text = re.sub(r"[*#_`>|]", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"-{3,}", "", text)
    text = re.sub(r"^\s*$\n", "", text, flags=re.MULTILINE)
    return text.strip()


def generate_tts_sync(text: str, output_path: str, voice: str = "zh-CN-YunxiNeural", rate: str = "+0%") -> str:
    """同步版本。"""
    return asyncio.run(generate_tts(text, output_path, voice, rate))

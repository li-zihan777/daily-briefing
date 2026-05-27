"""每日文献精读早报 - 配置文件

所有敏感信息从环境变量或 .env 文件读取。
复制 .env.example 为 .env 并填入你的配置。
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# 加载 .env 文件（项目根目录）
load_dotenv(Path(__file__).parent / ".env")

# === PubMed 检索关键词（按需修改） ===
KEYWORDS = [
    "gastrointestinal cancer",
    "digestive system neoplasms",
    "esophageal cancer",
    "gastric cancer",
    "colorectal cancer",
    "exosome",
    "extracellular vesicle",
    "tuberculosis",
    "microfluidics",
    "nano-diagnosis",
    "nanodiagnosis",
    "nano-diagnostic",
]

# === LLM API 配置 ===
LLM_API_KEY = os.environ.get("LLM_API_KEY", "")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.xiaomimimo.com/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "mimo-v2.5-pro")

# === TTS 配置（edge-tts，免费无需 API key） ===
TTS_VOICE = os.environ.get("TTS_VOICE", "zh-CN-YunxiNeural")
TTS_RATE = os.environ.get("TTS_RATE", "+0%")

# === 输出配置 ===
OUTPUT_DIR = os.environ.get("OUTPUT_DIR", str(Path(__file__).parent / "output"))
MAX_PAPERS_DISPLAY = 30
TOP_N = 5

# === 企微 Webhook（留空则不推送） ===
WECHAT_WEBHOOK_URL = os.environ.get("WECHAT_WEBHOOK_URL", "")

# === Obsidian 知识库路径（留空则不导出） ===
OBSIDIAN_VAULT = os.environ.get("OBSIDIAN_VAULT", "")

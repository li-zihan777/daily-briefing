# 每日文献精读早报

自动从 PubMed 抓取最新文献，调用 LLM 生成深度精读摘要，合成语音播报，并推送到企业微信 / Obsidian。

## 功能特性

- **智能文献检索**：按研究领域关键词从 PubMed 抓取近 30 天文献，优先 CNS 主刊及子刊
- **自动去重**：记录已读文献 PMID，避免重复推荐
- **LLM 深度解读**：调用 MiMo / Claude 等大模型生成四模块精读摘要（身份背景、深度解析、学术脉络、跨界思考）
- **语音播报**：使用 edge-tts（免费）将摘要合成为 MP3 语音
- **多渠道推送**：支持企业微信 Webhook 推送（文本 + 音频文件）
- **知识库导出**：可导出为 Obsidian 笔记（含 YAML frontmatter 和 wiki-link）

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/your-username/daily-briefing.git
cd daily-briefing
```

### 2. 安装依赖

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的配置：

```env
# 必填：LLM API Key
LLM_API_KEY=your_api_key_here

# 可选：修改 LLM 端点和模型
LLM_BASE_URL=https://api.xiaomimimo.com/v1
LLM_MODEL=mimo-v2.5-pro

# 可选：企业微信推送
WECHAT_WEBHOOK_URL=https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx

# 可选：Obsidian 导出
OBSIDIAN_VAULT=/path/to/your/vault
```

### 4. 运行

```bash
python main.py
```

输出文件保存在 `output/YYYY-MM-DD/` 目录下。

## 配置说明

### 环境变量

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `LLM_API_KEY` | 是 | - | LLM API 密钥 |
| `LLM_BASE_URL` | 否 | `https://api.xiaomimimo.com/v1` | LLM API 端点 |
| `LLM_MODEL` | 否 | `mimo-v2.5-pro` | 模型名称 |
| `TTS_VOICE` | 否 | `zh-CN-YunxiNeural` | edge-tts 音色 |
| `TTS_RATE` | 否 | `+0%` | 语速调节 |
| `WECHAT_WEBHOOK_URL` | 否 | - | 企微机器人 Webhook |
| `OBSIDIAN_VAULT` | 否 | - | Obsidian Vault 路径 |

### 可用音色

edge-tts 提供多种中文音色：

| 音色 | 性别 | 风格 |
|------|------|------|
| `zh-CN-YunxiNeural` | 男 | 年轻、活力（默认） |
| `zh-CN-YunyangNeural` | 男 | 成熟、专业 |
| `zh-CN-XiaoxiaoNeural` | 女 | 温柔、亲切 |
| `zh-CN-XiaoyiNeural` | 女 | 活泼、甜美 |

在 `.env` 中修改 `TTS_VOICE` 即可切换。

## 自定义

### 修改研究方向

编辑 [summarizer.py](summarizer.py) 中的 `SYSTEM_PROMPT`，将研究方向改为你的领域：

```python
SYSTEM_PROMPT = """你是一位资深的科研导师，正在为一名准博士生（研究方向：你的研究方向）做每日文献精读辅导。
...
"""
```

### 修改检索关键词

编辑 [config.py](config.py) 中的 `KEYWORDS` 列表：

```python
KEYWORDS = [
    "your keyword 1",
    "your keyword 2",
]
```

## 定时任务

使用 crontab 实现每日自动推送：

```bash
# 编辑 crontab
crontab -e

# 添加（每天早上 7:30 运行）
30 7 * * * /path/to/daily-briefing/run.sh
```

`run.sh` 会自动检测虚拟环境并运行程序，日志输出到 `output/cron.log`。

## 项目结构

```
daily-briefing/
├── main.py              # 主程序入口
├── config.py            # 配置管理（环境变量）
├── pubmed_fetcher.py    # PubMed 文献抓取
├── summarizer.py        # LLM 摘要生成
├── tts_generator.py     # 语音合成（edge-tts）
├── wechat_push.py       # 企业微信推送
├── obsidian_export.py   # Obsidian 导出
├── run.sh               # 定时任务脚本
├── requirements.txt     # Python 依赖
├── .env.example         # 环境变量模板
├── .gitignore
├── LICENSE
└── README.md
```

## 常见问题

**Q: 如何获取 LLM API Key？**

支持任何兼容 Anthropic API 格式的服务。推荐：
- [MiMo API](https://xiaomimimo.com) — 小米 MiMo 大模型
- [Anthropic Claude](https://console.anthropic.com) — Claude API

**Q: edge-tts 需要 API Key 吗？**

不需要。edge-tts 使用微软 Azure 免费 TTS 服务，无需任何密钥。

**Q: 文献抓取为空怎么办？**

- 检查网络是否能访问 PubMed（部分地区可能需要代理）
- 修改 `config.py` 中的 `KEYWORDS` 关键词
- PubMed E-utilities 有访问频率限制，频繁请求可能被临时封禁

**Q: 如何同时推送多人？**

企微 Webhook 目前只支持单个机器人。如需推送到多个群，可配置多个 Webhook 或使用企微应用消息推送。

## License

[MIT](LICENSE)

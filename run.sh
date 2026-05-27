#!/bin/bash
# 每日文献早报 - 定时运行脚本

# 自动定位到脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# 激活虚拟环境（优先 .venv，其次 venv）
if [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
elif [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

TODAY=$(date +%Y-%m-%d)
REPORT_FILE="output/${TODAY}/report_${TODAY}.md"

# 如果传入 check 参数，检查今天是否已推送
if [ "$1" = "check" ]; then
    if [ -f "$REPORT_FILE" ]; then
        echo "[$TODAY] 今日已推送，跳过"
        exit 0
    else
        echo "[$TODAY] 今日未推送，开始补发..."
    fi
fi

python main.py >> output/cron.log 2>&1

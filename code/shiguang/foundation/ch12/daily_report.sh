#!/usr/bin/env bash
# 用法：bash daily_report.sh [项目目录]
set -euo pipefail

PROJECT_DIR="${1:-$HOME/shiguang/ch10}"
# 日志统一放在 ch12/logs，脚本自己创建目录
LOG_DIR="$HOME/shiguang/ch12/logs"
LOG_FILE="$LOG_DIR/report.log"

mkdir -p "$LOG_DIR"
echo "[$(date '+%F %T')] start project=$PROJECT_DIR" >> "$LOG_FILE"

# ch10/main.py 读取失败时只 return，退出码仍是 0；先检查数据文件可读
# 先 cd 到项目，再跑 main.py；三步任一失败都进 else
cd_ok=0
products_ok=0
if cd "$PROJECT_DIR" && cd_ok=1 && [ -r products.csv ] && products_ok=1 && .venv/bin/python main.py >> "$LOG_FILE" 2>&1; then
    echo "[$(date '+%F %T')] ok" >> "$LOG_FILE"
else
    code=$?
    echo "[$(date '+%F %T')] failed project=$PROJECT_DIR exit=$code" >> "$LOG_FILE"
    [ "$cd_ok" = 1 ] && [ "$products_ok" = 0 ] && echo "[$(date '+%F %T')] failed: products.csv not readable" >> "$LOG_FILE"
    exit "$code"
fi

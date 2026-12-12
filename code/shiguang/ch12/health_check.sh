#!/usr/bin/env bash
# 最小巡检：磁盘、inode、内存、占用最高的进程、监听端口
set -uo pipefail

echo "== disk =="
df -h /
echo "== inode =="
df -i /
echo "== memory =="
free -h
echo "== top memory processes =="
ps aux --sort=-%mem | head -n 5
echo "== listening ports =="
ss -tlnp

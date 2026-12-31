# ch12 Linux 进阶与远程开发练习

- Python：3.12；`daily_report.sh` 调用第 10 章 `ch10` 项目的 `.venv/bin/python`
- 环境：默认 Windows 10/11 + WSL 2 + Ubuntu 24.04 LTS；云服务器/实验室机器是备选；本机 Linux 直接用
- 安装：`sudo apt install tmux cron rsync curl iproute2`（`lsof`/`shellcheck` 未装时按需补）
- 运行：在本书仓库的 `code/shiguang/foundation` 目录执行 `mkdir -p ~/shiguang && cp -r ch12 ~/shiguang/`；云服务器先 `ssh user@host "mkdir -p ~/shiguang"`，再 `scp -r ch12 user@host:~/shiguang/`。不要放在 `/mnt/c` 下跑
- 输入：第 10 章的 `~/shiguang/ch10`（8 行商品表 + `main.py` + `.venv`）；如果不在，先按第 11 章 §8 复制或重建
- 输出：`~/shiguang/ch12/logs/report.log`、`logs/cron.log`；`runbook.md` 由读者写
- 边界：8:00、2 分钟、60 秒都是教学构造，不是平台规则/SLA；不引入第三方 Python 依赖

## 文件

| 文件 | 职责 |
|---|---|
| `daily_report.sh` | 进入 `ch10`，用 `.venv/bin/python main.py` 生成汇总；把开始、成功/失败和退出码写进 `logs/report.log` |
| `health_check.sh` | 打印 `df -h`、`df -i`、`free -h`、内存占用前 5 的进程、`ss -tlnp` |
| `crontab.example` | 两条示例：`*/2` 测试、`0 8` 每日；注释说明时区与日志 |
| `.gitignore` | 忽略 `logs/*.log`、`.venv/`、`__pycache__/` |
| `logs/.gitkeep` | 确保 cron 重定向目标目录存在 |

## 第一次运行

先确认第 11 章的 `ch10` 能在 Linux 上跑：

```bash
ls ~/shiguang/ch10/main.py
ls ~/shiguang/ch10/.venv/bin/python
```

如果还没复制 starter，先在本书仓库的 `code/shiguang/foundation` 目录执行：

```bash
mkdir -p ~/shiguang
cp -r ch12 ~/shiguang/
```

云服务器读者在 Windows 的同一目录执行：

```powershell
ssh user@host "mkdir -p ~/shiguang"
scp -r ch12 user@host:~/shiguang/
```

然后运行：

```bash
cd ~/shiguang/ch12
bash daily_report.sh
```

`daily_report.sh` 默认项目目录是 `~/shiguang/ch10`；也可以把别的项目目录作为第一个参数：

```bash
bash daily_report.sh ~/shiguang/ch10
```

脚本在跑 Python 前先检查 `products.csv` 是否可读：第 10 章的 `main.py` 读取失败时只打印并 `return`，退出码仍是 0，不能只靠 Python 退出码判断成败。`products.csv` 缺失或不可读时，日志会多一行 `failed: products.csv not readable`，并以非 0 退出。

成功时 `logs/report.log` 参考输出（300 主线）：

```text
[2026-12-10 08:00:01] start project=/home/<user>/shiguang/ch10
读取 8 行，7 件有有效价格
价格上限 300 元：6 件，均价 128.17 元
跳过：SP007（面议）
[2026-12-10 08:00:01] ok
```

用 `code/shiguang/foundation/ch10` starter 重建的项目是 200 口径，输出 `5 件，均价 93.80 元`。两种都以你的 `MAX_PRICE` 为准，不判错。

运行 `bash daily_report.sh /nonexistent` 时，项目目录不存在：

```text
[2026-12-10 08:02:01] start project=/nonexistent
[2026-12-10 08:02:01] failed project=/nonexistent exit=1
```

如果项目目录存在但 `products.csv` 缺失，日志会多一行 `failed: products.csv not readable`。

如果 `.venv` 不存在，日志里会出现 bash 的 `No such file or directory`，并以 `failed project=... exit=127` 结束。

## cron

先手动跑一次，确认 `logs/` 存在；然后：

```bash
crontab -e
```

加入 `crontab.example` 里的测试行：

```text
*/2 * * * * bash $HOME/shiguang/ch12/daily_report.sh >> $HOME/shiguang/ch12/logs/cron.log 2>&1
```

等 4–6 分钟，看：

```bash
tail -n 20 ~/shiguang/ch12/logs/report.log
crontab -l
```

看到至少一次新的 `start`/`ok` 后，把 `*/2` 改成 `0 8 * * *`。WSL 关机后 cron 不跑；需要 7×24 定时就用常开的云服务器/实验室机器。

## 巡检

```bash
bash health_check.sh
```

输出是环境快照，不是性能基准；数值以本机为准。`ss -tlnp` 看进程名可能需要 `sudo`。

## runbook 模板

把下面内容写进 `~/shiguang/ch12/runbook.md`，每条按“现象→检查→处理→验证”写：

```markdown
# ch12 运行手册

## 1. 日志没新行
- 现象：
- 检查：crontab -l；service cron status；tail -n 20 logs/cron.log
- 处理：
- 验证：

## 2. 磁盘满
- 现象：No space left on device；df -h 100%
- 检查：df -h；df -i；du -sh ~/shiguang/* | sort -h
- 处理：truncate -s 0 logs/report.log；按日期分文件；确认没有进程还开着旧文件
- 验证：

## 3. 端口不通
- 现象：
- 检查：ss -tlnp；curl -I --max-time 5 http://127.0.0.1:8000
- 处理：
- 验证：

## 4. cron 没跑
- 现象：
- 检查：crontab -l；service cron status；which bash；grep CRON /var/log/syslog
- 处理：
- 验证：

## 5. venv 缺失
- 现象：No such file or directory；exit=127
- 检查：ls ~/shiguang/ch10/.venv/bin/python；~/shiguang/ch10/.venv/bin/python --version
- 处理：重建 venv、装 requirements
- 验证：
```

## 已知边界

- 只覆盖 `ch10` 的 8 行商品表；不按日期过滤，“每日”指每天跑一次；不新增数据、角色、业务规则。
- 8:00、2 分钟、60 秒是教学构造；不是平台规则/SLA。
- `health_check.sh` 只做最小巡检；生产监控/告警在方向 A 第 15 章。
- 端口转发以 VS Code Ports 面板为主；`ssh -L` 只作手动替代，第 11 章挑战 4 已做过一次。
- 不把私钥、真实日志、真实服务器地址提交到仓库。

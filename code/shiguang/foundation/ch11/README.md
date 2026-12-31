# ch11 Linux 基础练习

- Python：3.12；本章 starter 只用标准库，没有 `requirements.txt`
- 环境：默认 Windows 10/11 + WSL 2 + Ubuntu 24.04 LTS；云服务器/实验室机器是备选；本机 Linux 直接用
- 运行：在本书仓库的 `code/shiguang/foundation` 目录执行 `mkdir -p ~/shiguang && cp -r ch11 ~/shiguang/`；云服务器先 `ssh user@host "mkdir -p ~/shiguang"`，再 `scp -r ch11 user@host:~/shiguang/`。不要放在 `/mnt/c` 下跑
- 输入：无外部数据；`hello_linux.py`、`slow_task.py`、`mem_demo.py`、`thread_demo.py` 自带输出
- 输出：终端输出；`slow_task.py` 可用重定向写 `task.log`
- 边界：`mem_demo.py` 的 50 MB、`slow_task.py` 的 60 秒是教学构造，不是性能基准；`thread_demo.py` 只用于观察，不教线程编程

## 文件

| 文件 | 职责 |
|---|---|
| `hello_linux.py` | 打印用户、当前目录、Python 版本、CPU 数、系统 |
| `slow_task.py` | 每秒打印一行，共 60 秒；Ctrl+C 后以 130 退出 |
| `mem_demo.py` | 分配约 50 MB，打印 PID 与 `/proc` 里的内存/线程信息 |
| `thread_demo.py` | 起 3 个工作线程，保持 60 秒；只用于观察 `Threads` |
| `hello.sh` | 3 行脚本，用于 `chmod +x` 权限练习 |

## 首次运行

```bash
cd ~/shiguang/ch11
python3 hello_linux.py
python3 slow_task.py
```

`slow_task.py` 在前台每秒打印一行；按 Ctrl+C 停止，终端会显示“收到 Ctrl+C，退出”。再开一个终端，可以观察进程：

```bash
python3 slow_task.py
# 另一个终端
ps -o pid,ppid,stat,cmd -C python3
```

内存与线程：

```bash
python3 mem_demo.py
# 另一个终端
ps -o pid,rss,vsz,cmd -p <PID>
grep -E 'VmRSS|Threads' /proc/<PID>/status

python3 thread_demo.py
# 另一个终端
ps -T -p <PID>
grep Threads /proc/<PID>/status
```

权限：

```bash
chmod 644 hello.sh
./hello.sh   # Permission denied
chmod +x hello.sh
./hello.sh
```

参考输出（第一次应看到 `Permission denied`；加执行位后）：

```text
hello from <user>@<host>
<日期>
```

## 参考输出

`hello_linux.py`（值随环境变化）：

```text
user=<user>
cwd=/home/<user>/shiguang/ch11
python=3.12
cpu=8
os=Ubuntu 24.04.x LTS
platform=Linux-...
```

> 正文只要求 Python 3.12，不要求补丁号；上面的 `3.12` 是 `sys.version_info` 的主次版本。

`slow_task.py`：

```text
开始处理，按 Ctrl+C 停止
[01] 正在处理...
[02] 正在处理...
...
```

`mem_demo.py`（Linux）：

```text
PID=12345，已分配并触碰 50 MB，保持 60 秒
VmSize:	   ...
VmRSS:	   ...
Threads:	  1
```

`thread_demo.py`：

```text
PID=12345，主线程 + 3 个工作线程，保持 60 秒
active_count=4
```

## 把第 10 章项目搬上 Linux

本章默认使用第 10 章的 `ch10` 项目。第 10 章正文走完的读者，`main` 是 300 口径：

```bash
cp -r /mnt/d/shiguang/ch10 ~/shiguang/ch10   # WSL
# 云服务器：在 Windows PowerShell 里用 scp -r 上传
cd ~/shiguang/ch10
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
python -m pytest -q
python -m compileall -q main.py report.py test_report.py
ruff check .
ruff format --check .
git status
```

300 主线参考输出：

```text
读取 8 行，7 件有有效价格
价格上限 300 元：6 件，均价 128.17 元
跳过：SP007（面议）
```

用 `code/shiguang/foundation/ch10` starter 重建的读者是 200 口径：

```text
读取 8 行，7 件有有效价格
价格上限 200 元：5 件，均价 93.80 元
跳过：SP007（面议）
```

两种都以你自己的 `MAX_PRICE` 为准，不判错。`pytest` 参考 4 passed；`ruff` 与 `compileall` 通过。`git status` 只在使用 Git 时跑；用 starter 重建、目录里没有 `.git` 时可跳过。

> `requirements.txt` 已锁定 ruff 版本；先按锁定版本安装再跑。`ruff` 默认排除 `.venv`；`compileall` 只编译项目源码文件，不递归 `.venv`。

## Linux 运行记录模板

把下面内容写进 `linux-run.md`，放在 `~/shiguang/ch11/`：

```markdown
# Linux 运行记录

- 环境路线：WSL 2 / 云服务器 / 本机 Linux
- 发行版：
- Python 版本：
- 当前用户与家目录：

## 命令与输出

（贴 `whoami`、`python3 --version`、`ls -l hello.sh`、`ps -o pid,ppid,rss,cmd -p $$` 等关键行）

## 遇到的 3 个问题与修复

1.
2.
3.

## Windows 与 Linux 的差异

-
```

## 已知边界

- 只覆盖本章 starter 与第 10 章的 8 行商品表；不引入第三方 Python 包。
- `slow_task.py` 的 60 秒、`mem_demo.py` 的 50 MB 是教学构造。
- `thread_demo.py` 只用于观察 `Threads`；第 17 章再讲并发编程。
- 云服务器路线不写厂商界面与价格；按官方文档创建 Ubuntu 24.04 LTS 实例，练完关机或释放。

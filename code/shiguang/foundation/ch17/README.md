# ch17 并发与异步参考实现

## 1. 这是什么

`code/shiguang/foundation/ch17/` 是第 17 章的参考实现：用同一份 8 行商品表，模拟 8 次远程查询，分别用串行、线程池、`asyncio` 和进程池跑，观察“等待重叠”和“CPU 并行”的差别。它不访问网络，也不代表拾光集市已经上线了某个查询服务；所有等待与失败都是构造示例。

`ch16` 保持只读；本章从 `ch16` 复制 `products.csv`，但只读 `item_id` 列，不读取价格字段，也不做任何业务推断。真实 HTTP、状态码与 JSON 在第 23 章，异步 HTTP 客户端在方向 A 第 5 章。

## 2. 环境要求

- Python 3.12；不是 3.12 时用 `py -3.12` 创建工作环境。
- Windows PowerShell 为主；macOS/Linux 把激活命令换成 `source .venv/bin/activate`。
- 安装依赖需要联网一次；本章运行时只用标准库，`requirements.txt` 只含 pytest/ruff 等开发工具。
- 普通 CPU 笔记本即可；无 GPU；不需要 AI 账号或 API key。
- 本章以 Windows + PowerShell 为主；macOS/Linux 未验证。进程池在 Windows 用 spawn，启动开销和 `if __name__ == "__main__"` 守卫的写法和 Linux/macOS 不同。

## 3. 安装

先把本书仓库的 `code/shiguang/foundation/ch17` 整个目录复制到自己的练习目录。下面的 `<练习目录>` 换成复制目标的父目录；Windows 没有 D 盘就用 `C:`，macOS/Linux 用 `~/练习目录`。

```powershell
cd <练习目录>\ch17
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

激活被策略拦住时，把后面的 `python` 换成 `.\.venv\Scripts\python.exe`。

## 4. 配置

默认值写在 `settings.py`；环境变量可覆盖：

| 变量 | 默认 | 作用 |
|---|---|---|
| `SHIGUANG_DELAY` | `0.2` | 每次模拟查询等待的秒数 |
| `SHIGUANG_WORKERS` | `8` | 线程池的 worker 数 |
| `SHIGUANG_CPU_WORKERS` | `4` | CPU 对比的线程/进程数 |
| `SHIGUANG_CPU_ROUNDS` | `1500000` | CPU 任务的循环规模 |
| `SHIGUANG_FAIL_IDS` | 空 | 要注入失败的 `item_id`，逗号分隔，如 `SP007` |

每条命令显式设/清变量，不依赖 PowerShell 会话残留：

```powershell
$env:SHIGUANG_DELAY = "0.2"; $env:SHIGUANG_WORKERS = "8"; $env:SHIGUANG_FAIL_IDS = ""; python main.py threads
```

macOS/Linux 用前缀赋值：

```bash
SHIGUANG_DELAY=0.2 SHIGUANG_WORKERS=8 SHIGUANG_FAIL_IDS= python main.py threads
```

`.env.example` 是变量清单，不是密钥文件。

## 5. 运行

```powershell
python main.py sequential
python main.py threads
python main.py async
python main.py stream
python main.py cpu
python main.py heartbeat
```

输出形态：

```text
模式=sequential 成功=8 失败=0 总耗时=<本机数值>s
模式=threads 成功=8 失败=0 总耗时=<本机数值>s
模式=async 成功=8 失败=0 总耗时=<本机数值>s
[<本机数值>s] SP001 ok
...
模式=stream 总耗时=<本机数值>s
CPU 任务：8 个，rounds=<本机数值>
sequential=<本机数值>s
threads(4)=<本机数值>s
processes(4)=<本机数值>s
heartbeat：阻塞版 ticks=<本机数值>，to_thread 版 ticks=<本机数值>
```

时间数字必须在本机跑后填写；只看同一台机器上的相对差异。并发不承诺加速比：线程/async 让等待重叠，进程池才可能让纯 Python CPU 任务并行；小任务加进程启动开销后可能更慢。

注入一个失败：

```powershell
$env:SHIGUANG_FAIL_IDS = "SP007"; python main.py threads; Remove-Item Env:SHIGUANG_FAIL_IDS
```

PowerShell 的 `$env:` 会留在当前会话；这条命令在同一行清掉。bash 用 `SHIGUANG_FAIL_IDS=SP007 python main.py threads` 的前缀写法，不会污染后续命令。预期：成功 7、失败 1，其他结果不丢；`SP007` 的失败信息是构造示例。

## 6. 测试与检查

```powershell
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q main.py settings.py fetch.py runners.py cpu_task.py async_patterns.py thread_safety.py tests
```

进程池的自动化测试用 `subprocess` 调 `python main.py cpu`，只断言退出码和输出关键字，不断言耗时；核心逻辑用纯函数测试。不要在 Jupyter/交互式窗口里跑 `asyncio.run` 或进程池；用脚本运行。

当前参考实现状态：未在本机执行 pytest/ruff/compileall；维护者 `review-record.md` 记录意图、改动、跑过什么、查过什么、发现、结论、残余风险。命令写在这里不等于已经通过。

## 7. 文件职责

| 文件 | 职责 |
|---|---|
| `fetch.py` | 模拟同步/异步查询；固定延迟；可注入失败；不访问网络 |
| `runners.py` | 串行、线程池、async、进程池运行器；只读 `item_id` |
| `cpu_task.py` | 纯 Python CPU 密集任务；线程/进程对比用 |
| `async_patterns.py` | `async_timer`、`stream_details`、`heartbeat` |
| `thread_safety.py` | 共享计数器竞态 + `Lock` 修复 |
| `main.py` | CLI 入口；stdout 放结果与耗时，logging 走 stderr |
| `settings.py` | 环境变量默认值 |
| `tests/` | 结果一致性、失败路径、async 清理、CLI/进程池烟雾测试 |
| `CHECKLIST.md` | 最小工程规范清单与当前状态 |
| `review-record.md` | 维护者 G8 审查记录：意图/改动/跑过什么/查过什么/发现/结论/残余风险 |
| `.github/workflows/ci.yml` | 章节目录内的 Windows CI 示例；不会被 GitHub Actions 自动读取 |

## 8. 边界

- 本章是模拟 I/O，不是真实 HTTP；真实请求在第 23 章与方向 A 第 5 章。
- 线程适合等待多的 I/O；纯 Python CPU 任务受 GIL 限制，线程通常不加速；进程池有启动和序列化开销。
- `asyncio` 是单线程协作式调度；`time.sleep` 会堵住整个事件循环，阻塞调用要用 `asyncio.to_thread`。
- 共享可变状态要加锁；`+=` 不是原子操作，GIL 不保证它安全。
- 时间数字是本机复现，不是性能承诺；macOS/Linux 未验证。

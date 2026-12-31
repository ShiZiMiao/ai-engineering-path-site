# ch02 环境检查

- Python：3.12
- 建环境：`python -m venv .venv`（不是 3.12 就用 `py -3.12 -m venv .venv`）
- 激活：`.\.venv\Scripts\Activate.ps1`；失败就把下面所有 `python` 换成 `.\.venv\Scripts\python.exe`
- 安装依赖：`python -m pip install requests==2.34.2`
- 运行与预期：`python check_env.py`，看到四行输出（Python 版本、解释器、当前目录、requests 版本）

"""让直接运行 `pytest` 时把章节目录加入导入路径。

测试文件在 `tests/` 下，`from server import create_server` 需要章节目录在
`sys.path` 上。pytest 默认只把 `tests/` 加进去；根目录的 conftest.py 会先被
导入，pytest 会把它的目录（本章目录）加入 `sys.path`，所以 `pytest` 与
`python -m pytest` 都能跑。`pyproject.toml` 里的 `pythonpath = ["."]` 是
第二道保险。
"""

"""C15 参考实现 CLI 入口：bullets / star / followups / summary / check / figures。

只用 Python 3.12 标准库，CPU-only、离线；不联网、不调用 GPU、不调用任何外部模型或平台 API；
夹具全是测试夹具/构造示例，不是数据集、不是真实简历/招聘材料/面试记录。
数据子命令与 summary 的夹具参数必须显式传入，无默认值；缺参/非法退 2 并在 stderr 打 error:。
退出码：ok → 0；ok_with_skip / fail → 1；参数/输入/夹具/规则文件错误 → 2。
"""

from __future__ import annotations

import sys

import resume_checks


def main(argv: list[str] | None = None) -> int:
    return resume_checks.main(argv)


if __name__ == "__main__":
    sys.exit(main())

# code/shiguang/foundation/ch02/check_env.py
import os
import platform
import sys

import requests

print("Python 版本：", platform.python_version())
print("解释器：", sys.executable)
print("当前目录：", os.getcwd())
print("requests 版本：", requests.__version__)

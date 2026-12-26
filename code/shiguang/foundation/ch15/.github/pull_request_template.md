## 改了什么

## 为什么

## 怎么验证

- [ ] `python -m pytest -q`
- [ ] `ruff check .`
- [ ] `ruff format --check .`
- [ ] `python -m compileall -q main.py settings.py logging_setup.py report.py models.py export.py tests`

## 风险与边界

## 自审

- [ ] diff 只包含这次要改的内容
- [ ] 没有 `.env`、密钥、`.venv`、日志
- [ ] README 已同步
- [ ] CI 命令与本地一致；未验证项有标注

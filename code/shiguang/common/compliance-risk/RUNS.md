# compliance-risk 公共源运行记录

> 运行环境目标：Windows，Python 3.12，CPU-only，离线，纯标准库；无 GPU / API key / Docker / 云。`fixtures/` 为测试夹具，不是数据集；示例参数不是法律要求 / 不是合规结论 / 不是真实组织读数。

## 实跑结果（在 `code/shiguang/common/compliance-risk/`）

以下项目**未运行（未验证）**，不预填结论；实跑后按实际输出更新本表：

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 未运行（未验证） |
| `python -m ruff check .` | 未运行（未验证） |
| `python -m ruff format --check .` | 未运行（未验证） |
| `python -m compileall -q .` | 未运行（未验证） |
| `python main.py license --ledger fixtures/fixture_license_ok.json` | 未运行（未验证） |
| `python main.py label --ledger fixtures/fixture_label_ok.json` | 未运行（未验证） |
| `python main.py safety --cases fixtures/fixture_content_safety_ok.json --taxonomy fixtures/fixture_content_taxonomy.json` | 未运行（未验证） |
| `python main.py risk --assessment fixtures/fixture_risk_ok.json` | 未运行（未验证） |
| `python main.py incident --report fixtures/fixture_incident_ok.json` | 未运行（未验证） |
| `python main.py review --ledger fixtures/fixture_review_ok.json` | 未运行（未验证） |
| `python main.py --help` | 未运行（未验证） |

## 未验证

- 上述运行项均未执行，结果未验证。
- macOS / Linux 实机、远端 CI、`quarto render` 与 Mermaid 视觉验证未验证。
- 真实法务意见、监管备案/报告、内容审核服务、治理审计/认证与第三方评估属 L3 地图范围，未实现、未验证。
- 示例参数/规则/阈值/策略/复核周期均来自夹具，不是真实组织合规读数。

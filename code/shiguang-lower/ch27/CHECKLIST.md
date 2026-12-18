# 第 27 章检查清单

> 用途：读者侧与作者/调度方分开。读者侧命令可本地跑；作者/调度方工程门不由读者重建。

## 读者侧（L2）

- [ ] `python selfcheck.py --demo` 输出“构造示例，不是建议”，合计与 §4.2 一致。
- [ ] 用自己三项分数重跑：`python selfcheck.py --interest ... --strength ... --tolerance ...`。
- [ ] 两项同分→两本各试读第 1 章；三项同分→三本各试读第 1 章（时间不够再选两本并写理由）。
- [ ] `DECISION.md` 填了证据盘点、三分制理由、四个约束、第一选择/备选、试读章、30 天计划、复评点。
- [ ] 试读：A1/B1/C0→C1；C 分两步（C0 第 1 节数学自测 + C1 第 1 节数据流）；方向册未发布时标“L2 试读暂不可完成”，可做表 27.5 预备动作，但不计试读。
- [ ] 记录三信号：时间、卡点、想不想继续。
- [ ] 本地工程门：`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`。
- [ ] 无密钥、无网络、无真实个人信息。

## 作者/调度方（待调度方实跑）

- [ ] `quarto render`（整书）通过，第 27 章与 `foundation-lower/graduation.qmd` 出现在目录。
- [ ] 图 27.1、27.4 浅/深 SVG 在浏览器目检；图 27.2/27.3 Mermaid 渲染正常。
- [ ] `.github/workflows/chl27.yml` 在远端 CI 通过（ruff/format/compileall/pytest）。
- [ ] `review-record/chl27.md` 与 `RUNS.md` 的“未跑/待实跑”状态复核。

> 本会话没有执行环境；以上作者/调度方工程门全部**待调度方实跑**，不写成“已通过”。

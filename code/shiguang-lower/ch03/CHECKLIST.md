# 第 3 章自检清单

> 勾选规则：`[x]` = 已静态核对，或已有书中复跑读数；`[ ]` = 未执行/未验证，
> 不因“应该能过”而勾选。ruff/pytest/CI 未跑就保持未勾选。

## 结构与教学

- [x] 8 个编号 H2 + 1 个 unnumbered 章末块；没有第 9 节。
- [x] 章首含前置、设备、读法、目标、产出物、本章问题、下一章问题。
- [x] 折叠 callout 含时效/分册/概念预算/层级/工具层/工程门/写法/数据边界/算力与验证。
- [x] 概念簇 3 个：C03-1 GPU 与设备、C03-2 显存账本与层级、C03-3 受限训练与诊断（三个动作）。
- [x] L1→L2→L3 递进；L3 标 🔴 可跳过；没有把 L3 塞进 L1。
- [x] 每节先问题/直觉，再代码/公式，再边界；没有“显然/易得/众所周知”。
- [x] 本章为 🟡 选读；L1/L2 是选读附加验收，不写“方向 C/E2 必读”。

## 代码

- [ ] `device-report`、`vram-budget` 未复跑；`bench`/`profile`/`grad-accum` 已有书中读数。
- [x] `grad-accum` 判据 `< 1e-4`；书中复跑 `grad_max_abs_diff=1.583e-08`；`loss/accum_steps` 与 `zero_grad()` 位置正确。
- [x] AMP 只在 CUDA 启用；CPU 不假装有收益。
- [x] OOM 只在 CUDA、分配模型前限流、CPU skip、捕获 `torch.cuda.OutOfMemoryError`、不实际吃满整卡；API 不可用时不触发、不做不受限分配。
- [x] `requirements.txt` 不锁 `+cpu`；README 给 CPU/CUDA 两种官方安装命令。
- [ ] `ruff check`、`ruff format --check`、`compileall`、`pytest` 未执行，保持未勾选。
- [ ] CI 只覆盖 CPU；GPU 测试 `skipif`；Actions 未实跑，不能写“CI 通过”。

## 数据与事实

- [x] 合成数据标“合成教学数据，不对应拾光真实字段”；不写入案例圣经。
- [x] 四笔主账 + 临时开销表标“估算”；参数 2,166,785 与公式一致。
- [x] `bench` CSV 为 7 列（device/batch/amp/step_ms/samples_per_s/peak_mem_mb/status），与 stdout、README、正文一致。
- [x] GPU 数字带“未验证（本机无 GPU）”或实测环境行；不写加速比/百分比。
- [x] 图 1 示意、图 2 估算、图 3 CPU 三个实测点（512 无点）、图 4 流程、图 5 Mermaid。
- [x] 不写具体 GPU 型号排名/价格/租卡推荐/TFLOPS/带宽。
- [x] 不引用附录五；只回链基础上第 1 章 §5。

## 文档同步

- [x] `book/_quarto.yml` 加本章。
- [x] `DEPENDENCIES.md` 加本章行，更新覆盖范围。
- [x] `GLOSSARY.md` 加本章术语，合并重复 Profiling，修正 master weights。
- [x] `STYLE.md` 补 `chl03` 路径示例。
- [x] `review-record/chl03.md`、`code/shiguang-lower/ch03/review-record.md`。
- [x] `_quarto-publish.yml`、`code/shiguang-lower/published.txt` 不加本章。
- [x] 文档同步已完成；Quarto 渲染未跑，G1 仍待主编复核。

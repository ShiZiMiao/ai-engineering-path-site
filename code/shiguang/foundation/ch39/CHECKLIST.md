# 第 39 章自检清单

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

- [x] `device-report`、`vram-budget`、`bench`、`profile`、`grad-accum` 已复跑：CPU 读数见正文；GPU 分支在 Linux + H20-3e GPU0（PyTorch 2.15.0+cu132，2026-12-23，单次）实跑。
- [x] `grad-accum` 判据 `< 1e-4`；书中复跑 `grad_max_abs_diff=1.583e-08`；`loss/accum_steps` 与 `zero_grad()` 位置正确。
- [x] AMP 只在 CUDA 启用；CPU 不假装有收益；H20-3e GPU0 实测 FP32 2.721 ms / AMP 2.960 ms（batch 128，单次，小模型不保证更快）。
- [x] OOM 只在 CUDA、分配模型前限流、CPU skip、捕获 `torch.cuda.OutOfMemoryError`、不实际吃满整卡；API 不可用时不触发、不做不受限分配；H20-3e GPU0 `--cap-mb 512` 捕获 OOM 后修复 PASS（peak=63.2 MB）。
- [x] `requirements.txt` 不锁 `+cpu`；README 给 CPU/CUDA 两种官方安装命令。
- [x] `ruff check`、`ruff format --check`、`compileall`、`pytest` 已执行：ruff/format 通过，19 passed、8 skipped（练习 TODO 默认 skip），2026-12-23。
- [x] CI `ch39.yml` 通过（7d622fb，2026-12-22）；CI 只覆盖 CPU，GPU 测试 `skipif`。

## 数据与事实

- [x] 合成数据标“合成教学数据，不对应拾光真实字段”；不写入案例圣经。
- [x] 四笔主账 + 临时开销表标“估算”；参数 2,166,785 与公式一致。
- [x] `bench` CSV 为 7 列（device/batch/amp/step_ms/samples_per_s/peak_mem_mb/status），与 stdout、README、正文一致。
- [x] GPU 数字带环境行（Linux + H20-3e GPU0，PyTorch 2.15.0+cu132，单次，共享卡）或明确标“其他显卡/环境未验证”；不写跨卡加速比/百分比。
- [x] 图 1 示意、图 2 估算、图 3 CPU 三个实测点（512 无点）、图 4 流程、图 5 Mermaid。
- [x] 不写具体 GPU 型号排名/价格/租卡推荐/TFLOPS/带宽。
- [x] 不硬引附录五；只回链第 1 章 §5（附录五见书末）。

## 文档同步

- [x] `book/_quarto.yml` 加本章。
- [x] `DEPENDENCIES.md` 加本章行，更新覆盖范围。
- [x] `GLOSSARY.md` 加本章术语，合并重复 Profiling，修正 master weights。
- [x] `STYLE.md` 补 `ch39` 路径示例。
- [x] `review-record/chl03.md`、`code/shiguang/foundation/ch39/review-record.md`。
- [x] 已进入 `_quarto-publish.yml` 与 `code/shiguang/foundation/published.txt`（线上已发布）。
- [x] 文档同步已完成；Quarto 渲染通过（本次收尾复验）。

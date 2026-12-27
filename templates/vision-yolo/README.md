# {{TITLE}}（{{CASE_ID}}）

{{SUMMARY}}

- **工具链**：`yolo`（[`vision/yolo/README.md`](../README.md)）
- **状态**：`{{STATUS}}`
- **规范**：[`docs/adding-a-project.md`](../../../docs/adding-a-project.md)

## 任务与数据

- 任务：待补充（检测 / OBB / 分割）
- 数据来源与许可：待补充（原始数据不入库）
- 类别与划分：见 [`configs/dataset.yaml`](configs/dataset.yaml)

## 快速开始

```bash
# 数据放到仓库外或本地 datasets/（已 gitignore）
# python3 scripts/prepare_data.py
# python3 scripts/train.py --config configs/train.yaml
```

**怎么确认它是好的**：写出验证集指标（mAP、逐类指标）与可复现命令。

## 数据、权重与许可

- 原始数据、`runs/`、权重本体不入 Git；权重发布到 Release / 对象存储
- 模型版本登记在 `models/<version>/`：模型卡 + `manifest.yaml`（URL、sha256）+ 小型指标
- Ultralytics YOLO 系列为 AGPL-3.0，仅作为外部训练环境依赖；不得提交其源码或官方权重

## 目录结构

```
{{CASE_ID}}/
├── case.yaml
├── README.md
├── configs/
├── scripts/
├── src/  tests/  docs/  assets/
└── models/<version>/
```

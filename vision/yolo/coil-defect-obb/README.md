# coil-defect-obb —— YOLO OBB 音圈缺陷检测

音圈缺陷检测的 OBB（旋转框）训练与部署方案。当前仓库保存方法论、路由实现与
验证记录；**原始数据集、训练产出和模型权重不入库**。

## 内容

| 位置 | 内容 |
| --- | --- |
| [`docs/yolo-obb-workflow.md`](docs/yolo-obb-workflow.md) | 数据与标注检查、YOLO11s-OBB 基线训练、三分支按类路由、ONNX 部署验证 |
| [`packages/robotics_algorithm/vision/obb_routing.py`](../../../packages/robotics_algorithm/src/robotics_algorithm/vision/obb_routing.py) | 运行时 OBB 候选按类路由的 NumPy 实现（部署端复用） |
| [`packages/robotics_algorithm/examples/`](../../../packages/robotics_algorithm/examples/) | 合成示例与 ONNX 路由对照脚本 |
| [`models/README.md`](models/README.md) | 模型权重登记说明（权重本体不入库） |

## 快速开始

```bash
# 运行 OBB 路由示例（无需数据集和权重）
PYTHONPATH=packages/robotics_algorithm/src python3 packages/robotics_algorithm/examples/obb_routing_demo.py
```

训练流程、推荐超参与 ONNX 对照步骤见 [`docs/yolo-obb-workflow.md`](docs/yolo-obb-workflow.md)。

## 数据、权重与许可边界

- 原始数据与标注：放在仓库外的 `datasets/`（已 gitignore），只保留数据配置与清单
- 训练产出（`runs/`）：本地保存，仅将小型 `metrics.json` 与配置快照随模型版本入库
- 模型权重（`*.pt` / `*.onnx` / `*.engine`）：发布到 GitHub Release 或对象存储，仓库只保留
  `models/<version>/` 下的模型卡、`manifest.yaml`（URL + sha256）与下载脚本
- 上游工具与预训练权重：Ultralytics YOLO 系列为 AGPL-3.0，与本仓库 Apache-2.0 不兼容，
  只作为外部训练环境依赖使用，**不随仓库分发其源码或官方权重**；使用者需自行确认
  数据、工具与模型许可

## 后续补齐

- [ ] 在 `configs/` 中补充脱敏后的 `dataset.yaml` / `train.yaml` 模板
- [ ] 补充 `scripts/` 训练、评估与导出入口
- [ ] 发布首版权重后，在 `models/` 下补充模型卡与 `manifest.yaml`

模板与规范见 [`docs/adding-a-project.md`](../../../docs/adding-a-project.md)。

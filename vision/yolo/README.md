# yolo —— YOLO 训练与部署案例

YOLO 系列（检测 / OBB / 分割等）的训练案例。可复用的训练框架放在
[`packages/vision_training/`](../../packages/)（按需新增），本目录只放具体案例。

> ⚠️ **许可提醒**：Ultralytics YOLO 系列采用 AGPL-3.0，与本仓库 Apache-2.0 不兼容。
> 其源码与官方预训练权重**不得**提交进仓库，只能作为外部训练环境依赖固定版本使用。
> 模型卡必须写明基座模型、数据与权重的许可情况；拿不准能否再分发的权重一律不入库。

## 数据与权重

- 原始数据、标注、`runs/` 训练产物、权重文件均不入 Git（见 [`.gitignore`](../../.gitignore)）
- **数据集训练配置**（`configs/dataset.yaml`）只描述数据来源、许可、类别与划分，不放数据本体
- 权重通过 GitHub Release / 对象存储发布，`models/<ver>/` 只存模型卡、`manifest.yaml`、小型指标与下载校验脚本

## 案例索引

<!-- catalog:start -->
| 案例 | 类型 | 状态 | 说明 |
| --- | --- | --- | --- |
| [`coil-defect-obb`](coil-defect-obb/README.md) | `vision-training` | `doc-only` | 音圈缺陷 OBB 的数据/训练/三分支路由方案与 ONNX 部署验证记录 |
<!-- catalog:end -->

## 新增案例

```bash
python3 tools/scaffold.py case <case-id> --toolkit yolo --kind vision-training
```

规范见 [`docs/adding-a-project.md`](../../docs/adding-a-project.md)。

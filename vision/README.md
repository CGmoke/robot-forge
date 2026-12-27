# vision/ —— 与机型解耦的视觉案例

本目录放**不绑定具体机器人**的视觉案例：纯训练、算法验证、传统视觉处理等。
一旦案例依赖某台机器人的相机、标定或平台环境，它应迁到
`robots/<robot-id>/cases/<case-id>/`，而不是留在这里。

## 目录约定

```
vision/
├── README.md
└── <toolkit>/                 # 工具链，kebab-case，例如 yolo / opencv
    ├── README.md              # 工具链说明 + 案例索引
    └── <case-id>/
        ├── case.yaml          # 必需：案例元数据
        ├── README.md          # 必需
        └── ...                # 配置、脚本、文档、模型卡
```

- 工具链目录只做分类与索引，不写业务逻辑；新增工具链只需增加 `vision/<toolkit>/README.md`
- 视觉案例只依赖 `packages/`，不依赖任何机型的 `platform/`
- 机器人与视觉案例之间只通过**模型制品**关联：训练案例维护 `models/<ver>/manifest.yaml`，
  机器人案例锁定版本与 `sha256`，不产生源码级跨案例依赖

## 数据与权重边界

| 内容 | 是否入库 | 说明 |
| --- | --- | --- |
| 原始数据 / 标注 | ❌ | 放本地或挂载的 `datasets/`（已 gitignore） |
| 训练产出 `runs/` | ❌ | 本地保存，仅小型指标与配置快照入库 |
| 权重 `*.pt` / `*.onnx` / `*.engine` 等 | ❌ | 放 GitHub Release 或对象存储 |
| 配置、代码、模型卡、`manifest.yaml`、下载校验脚本 | ✅ | 仓库内唯一可追溯来源 |

## 当前视觉案例

<!-- catalog:start -->
| 工具链 | 案例 | 类型 | 状态 | 说明 |
| --- | --- | --- | --- | --- |
| `yolo` | [`coil-defect-obb`](yolo/coil-defect-obb/README.md) | `vision-training` | `doc-only` | 音圈缺陷 OBB 的数据/训练/三分支路由方案与 ONNX 部署验证记录 |
<!-- catalog:end -->

## 新增方式

```bash
# 新增 YOLO 案例 -> vision/yolo/<case-id>/
python3 tools/scaffold.py case <case-id> --toolkit yolo --kind vision-training

# 新增 OpenCV 案例 -> vision/opencv/<case-id>/
python3 tools/scaffold.py case <case-id> --toolkit opencv --kind vision-cv
```

规范、模板与许可自检见 [`docs/adding-a-project.md`](../docs/adding-a-project.md)。

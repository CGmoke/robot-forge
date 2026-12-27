# 新增案例 / 机型 / 复用库

本仓库是 monorepo，内容按**归属**分三类：

| 目录 | 放什么 | 判断标准 |
| --- | --- | --- |
| `robots/<robot>/cases/<case>/` | 绑定某台机器人的案例 | 依赖该机型的硬件、平台环境、相机或标定 |
| `vision/<toolkit>/<case>/` | 与机型解耦的视觉案例 | 纯训练 / 算法验证 / 传统视觉，换台机器人依然成立；`toolkit` 目前有 `yolo`、`opencv` |
| `packages/<pkg>/` | 跨机型、跨案例复用的库 | 与具体机器人无关，可独立安装与测试 |

同机型多案例共用的代码放 `robots/<robot>/platform/`（按需出现，只有一个案例时不建空壳），跨机型共用再下沉到 `packages/`。

> 铁律：**案例之间不允许源码级互相依赖。** 机型案例只能依赖本机型的 `platform/` 与 `packages/`；视觉案例只能依赖 `packages/`。机器人与视觉案例之间只通过**模型制品**（`models/<ver>/manifest.yaml` 中的版本 + `sha256`）关联。

## 一、目录规范

### 机器人案例

```
robots/<robot-id>/
├── README.md                  # 必需：机型卡（硬件、平台环境、案例索引）
├── platform/                  # 可选：同机型多案例共用的 ROS 2 包 / 驱动 / 接口
└── cases/<case-id>/           # 必需：一个案例一个目录
    ├── case.yaml              # 必需：案例元数据（见第二节）
    ├── README.md              # 必需：案例入口文档
    ├── docs/  assets/         # 可选：长文档与演示图
    ├── scripts/               # 可选：构建 / 验证入口
    └── ros2_ws/src/<pkg>/     # 可选：ROS 2 工作空间
```

### 视觉案例

```
vision/<toolkit>/
├── README.md                  # 必需：工具链说明 + 案例索引
└── <case-id>/
    ├── case.yaml              # 必需
    ├── README.md              # 必需：任务、数据来源与许可、指标、复现入口
    ├── configs/               # dataset.yaml（只写元信息）/ train.yaml / eval.yaml
    ├── src/  scripts/  tests/ # 案例代码、入口与测试
    ├── docs/  assets/
    ├── runs/                  # gitignore：训练产物，本地保存
    └── models/<version>/      # 可选：模型卡 + manifest.yaml + 小型指标 + 下载脚本
```

YOLO 与 OpenCV 的骨架分别见 [`templates/vision-yolo/`](../templates/vision-yolo/) 与 [`templates/vision-opencv/`](../templates/vision-opencv/)；机器人案例见 [`templates/case-ros2/`](../templates/case-ros2/)。

### 命名

- 机型 / 案例 / 工具链目录：`kebab-case`，例如 `tianyi25`、`coil-defect-obb`
- ROS 2 包：`snake_case`，例如 `greeting_orchestrator`
- Python 包：`snake_case`，**目录名必须与 import 名一致**（历史教训：目录名与包名不一致导致测试全部 collection error）

## 二、case.yaml 规范

案例的元数据唯一入口是 `case.yaml`，**不要写 `robot` / `robots` 字段**——机型归属由目录路径决定。

```yaml
id: coil-defect-obb          # 必须与目录名一致
title: YOLO OBB 音圈缺陷检测
kind: vision-training        # ros2-deploy / vision-training / vision-cv / python / docs，可扩展
status: runnable             # runnable / hardware-required / doc-only / wip
summary: 一句话说明这个案例做什么
entries:                     # 可选：入口命令（键名自定，值必须是字符串）
  prepare: python3 scripts/prepare_data.py
  train: python3 scripts/train.py --config configs/train.yaml
  verify: python3 -m pytest tests
```

支持简单 YAML 子集（顶层键值、内联列表、一层嵌套映射）；值含特殊字符时用引号包住。

## 三、新增步骤（推荐用脚手架）

```bash
# 1) 新增机器人案例 -> robots/tianyi25/cases/<case-id>/
python3 tools/scaffold.py case <case-id> --robot tianyi25 --kind ros2-deploy

# 2) 新增视觉案例 -> vision/yolo/<case-id>/
python3 tools/scaffold.py case <case-id> --toolkit yolo --kind vision-training

# 视觉 OpenCV 案例：把 --toolkit 换成 opencv，kind 换成 vision-cv
# 3) 新增机型 -> robots/<robot-id>/
python3 tools/scaffold.py robot <robot-id> --title "机型名称"

# 4) 填充 case.yaml / README.md，刷新索引并自检
python3 tools/catalog.py
python3 tools/check.py
```

- `scaffold.py` 自动选择模板与目标目录，省略 `--robot` 时要求 `--toolkit`，反之亦然
- `catalog.py` 自动生成根 README、`robots/README.md`、机型卡、`vision/README.md` 及各工具链 README 中的案例索引；**不要手工编辑 `<!-- catalog:start -->` 与 `<!-- catalog:end -->` 之间的表格**，CI 会检查索引是否最新
- `check.py` 校验目录结构、manifest schema、失效链接、绝对路径、禁止入库的权重/数据文件与索引新鲜度

## 四、数据、权重与许可边界

| 内容 | 是否入库 | 处理方式 |
| --- | --- | --- |
| 原始数据 / 标注 | ❌ | 放本地或挂载的 `datasets/`（已 gitignore） |
| 训练产出 `runs/` | ❌ | 本地保存，只将小型 `metrics.json` 与配置快照随模型版本入库 |
| 权重 `*.pt` / `*.onnx` / `*.engine` 等 | ❌ | 发布到 GitHub Release 或对象存储；仓库只保留模型卡、`manifest.yaml`（URL + `sha256`）、小型指标与下载校验脚本 |
| 配置、代码、模型卡、manifest、下载脚本 | ✅ | 仓库内可审查、可追溯的唯一来源 |

- 模型卡至少写明：任务、基座模型与许可、数据来源/许可/版本、训练 commit 与配置快照、输入输出、指标、已知局限
- 训练脚本不得写绝对路径；数据路径通过参数或相对路径传入；固定随机种子
- **许可红线**：Ultralytics YOLO 系列为 AGPL-3.0，与 Apache-2.0 不兼容，其源码与官方预训练权重**不得**提交入仓库，只能作为外部训练环境依赖固定版本使用；优先选择 Apache-2.0 兼容的实现，并在模型卡中注明权重是否允许再分发

## 五、案例 README 模板

脚手架生成的模板位于 [`templates/`](../templates/)，核心结构如下：

````markdown
# <案例名>（<case-id>）

一句话说清这是什么机器人 / 解决什么问题。

## 能力一览 / 任务与数据

| 能力 / 项 | 入口 / 说明 |
| --- | --- |
| ... | ... |

## 快速开始

```bash
# 依赖 → 构建 → 运行（命令可直接复制）
```

**怎么确认它是好的**：给出验证命令与期望输出（指标、话题频率、TF 连通等）。

## 目录结构

```
```

## 数据、权重与许可（视觉 / 训练类必需）

## 深入阅读 / 已知边界
````

## 六、接入自检清单

提 PR 前逐条确认：

- [ ] **目录位置正确**：机型案例在 `robots/<robot>/cases/<case>/`，视觉案例在 `vision/<toolkit>/<case>/`
- [ ] **`case.yaml` 完整**：`id` 与目录名一致、无 `robot`/`robots` 字段、`entries` 均为可执行/可定位命令
- [ ] **能在干净环境跑起来**：从 `git clone` 开始，README 里的命令可以复制粘贴一路到底
- [ ] **有验证方法**：明确写出"怎么知道它是好的"，而不是只说"启动成功"
- [ ] **无绝对路径**：不出现 `/home/<个人>/...`；厂商平台或 systemd 部署工作空间等硬件专有固定路径仅可作为环境变量默认值（如 `/home/nvidia/xos`），并应支持覆盖
- [ ] **无私有资产且无大文件**：不含公司内部数据、密钥、`.env`、未授权第三方模型/网格/权重；数据与权重大文件不进入 Git
- [ ] **无构建产物**：没提交 `build/`、`install/`、`log/`、`runs/`、`__pycache__/`
- [ ] **有许可证**：新增第三方资源须说明来源与许可，且与 Apache-2.0 兼容
- [ ] **已通过「七、知识产权自检」**（硬性门槛，不过不接收）
- [ ] **本地通过检查**：`python3 tools/catalog.py --check` 与 `python3 tools/check.py` 全绿
- [ ] **CI 通过**：`.github/workflows/` 里的检查全绿
- [ ] **更新了 `CHANGELOG.md`**（重大新增/变更时；各 README 索引由 `catalog.py` 自动生成）

## 七、知识产权自检（硬性门槛）

**这一节比其它所有要求都重要。** 本项目曾因为这一条，把一个已经做完、构建验证通过的
完整仿真项目整体移出公开仓库 —— 见 [`NOTICE`](../NOTICE)。

### 绝对不可以提交

| 内容 | 为什么 |
| --- | --- |
| 机器人厂商交付的 URDF / STL / CAD / 网格 | 版权属厂商，随设备交付 ≠ 授权再分发 |
| 从厂商 SDK、厂商网盘、工控机里拷出的任何文件 | 同上，且可能违反保密条款 |
| 从别的二次开发仓库复制的模型或代码 | 你还需要看**那个**仓库的许可 |
| 许可证不明的数据集、模型权重 | 无法判断能否再分发 |
| 公司内部代码、配置、密钥、客户数据 | 保密义务 |
| 上游训练框架（如 AGPL 的 Ultralytics YOLO）源码与官方权重 | 与本仓库 Apache-2.0 不兼容；只可作为外部环境依赖使用 |

### 关键认知

- **"找不到官方开源仓库" ≠ "可以自由使用"。** 找不到授权 = 默认「保留所有权利」。
- **"别人也传了" ≠ "你也能传"。** 他们同样在被下架的风险中。
- **"这是我自己从模型推导出来的" 仍然是灰色地带。** 由第三方数据推导出的文件
  （例如按包围盒生成的简化几何）也应在 PR 里主动说明。
- **"训练出来的权重挂在仓库里"不叫可追溯。** 权重应与数据集许可、训练配置、sha256 一并登记；
  拿不准再分发许可时只保留模型卡与获取方式。
- **删掉文件 ≠ 从仓库里消失。** 历史 commit 里仍有，必须重写历史
  （`git filter-repo`）才算真正移除。
- ⚠️ **重写历史前必须先 commit。** `git filter-repo` 要求干净工作区，
  它在有未提交改动时可能重置工作区，把没提交的编辑全部冲掉（本项目踩过这个坑）。

### 如果你确实是合作方

合作高校 / 合作企业做二次开发时，请注意：**"二次开发合作" 通常只授权你使用，
不包含再分发**。发布前请确认三件事：

1. 合作协议里的**知识产权归属**与**成果发布 / 保密**条款怎么说
2. 你所在单位（学校 / 公司）的成果对外发布是否需要审批
3. 拿到权利人的**书面许可**，且范围写细：能否再分发？以什么许可证？能否使用商标名称？

### 提交前请回答自己

- [ ] 这个案例里的**每一个**模型 / 网格 / 数据集 / 权重，我都能说清来源和许可吗？
- [ ] 有没有哪个文件是"从厂商那里拿的"？如果有，删掉它
- [ ] 如果权利人明天来问，我能拿出书面许可吗？
- [ ] 我是否已经把这个案例的历史也一并清理干净（如果之前误传过）？

拿不准就先开 issue 问，**不要先传再说**。

## 八、不该放进来

- 与机器人 / 视觉开发无关的代码、课程作业、临时试验
- 只有一次大提交、无法复现的"代码倾倒"
- 体积巨大的二进制资源（原始点云、录屏、数据集、权重）——请用 Release 附件或外部存储，并在 README / manifest 里给出获取方式
- 有许可证冲突的代码或权重：本仓库是 Apache-2.0，GPL / AGPL 内容不能直接并入
- 任何未通过上文知识产权自检的内容

## 九、这个案例该不该独立成仓库

留在 monorepo 的信号：

- 还在快速演进，接口频繁变动
- 与仓库内其他案例共享概念、术语、约定
- 维护者就是仓库维护者本人

考虑拆出去独立仓库的信号：

- 有独立的外部使用者，需要自己的 issue 追踪与发布节奏
- 需要独立的 CI 时间或平台（例如只能在特定硬件上构建）
- 体积或依赖已经明显拖慢整个仓库的克隆与 CI
- **需要保密**（内部项目不要放在公开 monorepo 里，哪怕用子目录隔离）

即使拆出去，也建议在本仓库 `README.md` 的索引里保留一行链接，形成入口聚合。

<div align="center">

# RobotForge · 机器人锻造厂

**机器人软件的可复用构建块 + 可上真机的机型案例 + 与机型解耦的视觉案例** —— 一个仓库，三类内容。

聚焦 **天轶 2.5（Tianyi 2.5，tianyi25）** 人形机器人的实机工程，同时沉淀可复用算法库与 YOLO / OpenCV 视觉案例。

**关键词**：天轶 · 天轶 2.5 · Tianyi 2.5 · tianyi25 · 人形机器人 · ROS 2 · 机器人算法 · 运动学 · 栅格地图 · YOLO · OBB · 工业缺陷检测 · OpenCV

[![License](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![ROS 2](https://img.shields.io/badge/ROS%202-Jazzy-22314E.svg)](https://docs.ros.org/en/jazzy/)
[![tests](https://img.shields.io/badge/tests-161%20passed-brightgreen.svg)](packages/robotics_algorithm/tests)
[![CI](https://github.com/CGmoke/robot-forge/actions/workflows/python-ci.yml/badge.svg)](https://github.com/CGmoke/robot-forge/actions/workflows/python-ci.yml)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[简体中文](README.md) · [English](README.en.md)

</div>

---

## 📌 这是什么

RobotForge 是一个面向机器人软件开发的 **monorepo**，按**归属**分成三个内容区：

| 目录 | 放什么 | 现在有什么 |
| --- | --- | --- |
| [`packages/`](packages/) | 跨机型、跨案例复用的库 | `robotics_algorithm`：纯 Python 算法库，可 `pip install` |
| [`robots/`](robots/) | 机器人机型及其案例 —— 机器人相关的案例收在对应机型下 | `tianyi25` 机型；`cases/greeting` 天轶 2.5 迎宾实机工程 |
| [`vision/`](vision/) | 与机型解耦的视觉案例，按工具链分为 `yolo/` 与 `opencv/` | `yolo/coil-defect-obb` 音圈缺陷 OBB 检测方案与路由实现 |

三条设计原则：

| 原则 | 含义 |
| --- | --- |
| 🧩 **复用下沉** | 多个案例共用的代码抽成库，杜绝复制粘贴式复用 |
| 🔌 **与机型解耦** | `packages/` 与 `vision/` 下的代码不含绝对路径、不依赖具体机器人的配置 |
| 📦 **案例自描述** | 每个案例有 `case.yaml` 与 README；案例索引由工具自动生成，不手工维护多处目录 |

> 依赖只能单向：`案例 → 本机型 platform / packages`；案例之间**不允许**源码级互相依赖。共享部分一律下沉。

## 🗂 仓库里有什么

### 复用库

| 项目 | 是什么 | 技术栈 | 状态 |
| --- | --- | --- | --- |
| [`packages/robotics_algorithm`](packages/robotics_algorithm/README.md) | 8 个子包的 Python 构建块：3D 几何、占据栅格、平面逆运动学、针孔视觉、YAML/NPZ 序列化、IoU 跟踪、Modbus 夹爪、子进程桥接 | Python 3.10+ · numpy | ✅ **161 个单测，可安装** |

### 案例

<!-- catalog:start -->
| 归属 | 案例 | 类型 | 状态 | 说明 |
| --- | --- | --- | --- | --- |
| `robots/tianyi25` | [`greeting`](robots/tianyi25/cases/greeting/README.md) | `ros2-deploy` | `hardware-required` | 酒店迎宾 / 引导 / 送别全流程，7 个 ROS 2 包的实机工程 |
| `vision/yolo` | [`coil-defect-obb`](vision/yolo/coil-defect-obb/README.md) | `vision-training` | `doc-only` | 音圈缺陷 OBB 的数据/训练/三分支路由方案与 ONNX 部署验证记录 |
<!-- catalog:end -->

> ⚠️ 关于 `greeting`：这是跑在**真机**上的工程，依赖厂商随设备提供的平台环境
> （平台 `setup.bash`、`ros2_bridge_msgs`、`bodyctrl_msgs`）与一台真实的天轶 2.5。
> **没有机器人你无法把它跑起来**，但代码、接口契约与架构文档可以读、可以借鉴 ——
> 尤其是它的[接口契约冻结表](robots/tianyi25/cases/greeting/接口契约冻结表.md)与状态机设计。

## 🚀 快速开始

### A. 用 Python 算法库（30 秒，任何人都能跑）

```bash
git clone https://github.com/CGmoke/robot-forge.git
cd robot-forge/packages/robotics_algorithm
python -m pip install -e ".[test]"
python -m pytest          # 期望 161 passed
```

```python
from robotics_algorithm.geometry.boxes import iou
from robotics_algorithm.tracking.iou_tracker import IoUTracker

tracker = IoUTracker(min_hits=1)
frame = tracker.update([{"bbox": [0, 0, 10, 10], "label": "person"}])
print(frame[0]["track_id"], iou([0, 0, 10, 10], [2, 2, 12, 12]))
```

不安装也能用 —— 把 `src/` 加进 `PYTHONPATH`：

```bash
cd packages/robotics_algorithm
PYTHONPATH=src python -c "from robotics_algorithm.geometry.boxes import iou; print(iou([0,0,10,10],[2,2,12,12]))"
```

### B. 读迎宾案例（无需真机）

先看这三份文档，最短路径理解整条链路：

1. [案例总览与架构](robots/tianyi25/cases/greeting/README.md) —— 7 个包的分层、数据流、启动入口
2. [接口契约冻结表](robots/tianyi25/cases/greeting/接口契约冻结表.md) —— 接口名 / 字段 / QoS / 语义的**唯一事实来源**
3. [实机操作指南](robots/tianyi25/cases/greeting/greeting_ws/README.md) —— 编译、启动、触发、调试全流程

有真机时按操作指南执行即可：

```bash
source /opt/ros/jazzy/setup.bash
source <厂商平台>/setup.bash          # 提供 ros2_bridge_msgs / bodyctrl_msgs
cd robots/tianyi25/cases/greeting/greeting_ws
colcon build --symlink-install
source install/setup.bash
ros2 launch greeting_teleop greeting_bringup.launch.py
```

### C. 看视觉案例（无需数据集与权重）

- [YOLO OBB 音圈缺陷检测方案](vision/yolo/coil-defect-obb/README.md) —— 数据检查、基线训练、三分支按类路由与 ONNX 部署验证
- 运行时路由实现：[`packages/robotics_algorithm/vision/obb_routing.py`](packages/robotics_algorithm/src/robotics_algorithm/vision/obb_routing.py)

```bash
PYTHONPATH=packages/robotics_algorithm/src python3 packages/robotics_algorithm/examples/obb_routing_demo.py
```

## 🧱 仓库结构

```
robot-forge/
├── README.md / README.en.md            # 中 / 英文入口
├── NOTICE                               # 版权与来源声明
├── CONTRIBUTING.md                      # 怎么提 issue / PR
├── CHANGELOG.md                         # 版本变更记录
├── LICENSE                              # Apache-2.0
├── .github/                             # CI、issue / PR 模板
├── docs/
│   ├── adding-a-project.md              # 新增案例 / 机型 / 库的规范 + 知识产权自检
│   └── assets/
├── templates/                           # 新案例 / 新机型骨架（scaffold 使用）
├── tools/                               # scaffold.py / catalog.py / check.py
├── packages/                            # 跨案例复用库
│   └── robotics_algorithm/
│       ├── README.md                    # 模块索引与 API 概览
│       ├── robotics-algorithm-learning-guide.md   # 全模块学习指南
│       ├── pyproject.toml
│       ├── src/robotics_algorithm/      # geometry / gridmap / motion / vision / io / tracking / hardware / runtime
│       └── tests/                       # 161 个单测
├── robots/                              # 机型与机器人案例
│   ├── README.md                        # 目录约定 + 自动生成的案例索引
│   └── tianyi25/
│       ├── README.md                    # 机型卡（硬件、平台环境、案例索引）
│       └── cases/
│           └── greeting/
│               ├── case.yaml            # 案例元数据
│               ├── README.md            # 案例总览：分层、数据流、启动入口
│               ├── 接口契约冻结表.md      # 接口的唯一事实来源（内网地址已脱敏）
│               └── greeting_ws/         # ROS 2 工作空间（7 个包 + systemd 自启脚本）
│                   ├── README.md        # 实机操作指南
│                   └── src/
│                       ├── greeting_interfaces/     # msg / srv / action，依赖最底层
│                       ├── greeting_body/           # 上半身动作服务端
│                       ├── greeting_nav/            # 底盘 REST 导航服务端
│                       ├── greeting_voice/          # 语音播报
│                       ├── greeting_voice_bringup/  # 语音交互模式启停运维脚本
│                       ├── greeting_teleop/         # 手柄网关 + 命令桥
│                       └── greeting_orchestrator/   # 迎宾状态机（唯一指挥者）
├── vision/                              # 与机型解耦的视觉案例
│   ├── README.md
│   ├── yolo/
│   │   ├── README.md
│   │   └── coil-defect-obb/             # YOLO OBB 音圈缺陷检测案例
│   │       ├── case.yaml / README.md
│   │       ├── docs/yolo-obb-workflow.md
│   │       └── models/                  # 权重登记说明（权重本体不入库）
│   └── opencv/
│       └── README.md
└── datasets/                            # gitignore：本地/挂载原始数据
```

## 🖥 环境要求

| 用途 | 要求 |
| --- | --- |
| Python 库 | Python 3.10+，仅硬依赖 `numpy`；可选依赖按需安装（`[vision]` / `[hardware]` / `[yaml]`） |
| 迎宾案例 | Ubuntu 24.04 + ROS 2 Jazzy + **天轶 2.5 真机**及其平台环境 + knewbots 底盘（REST `:9090`） |
| 仓库检查工具 | Python 3.10+，仅标准库（`tools/` 无需安装依赖） |

## 📚 文档索引

| 文档 | 内容 |
| --- | --- |
| [`packages/robotics_algorithm/README.md`](packages/robotics_algorithm/README.md) | 模块索引、安装方式与 API 概览 |
| [`robotics-algorithm-learning-guide.md`](packages/robotics_algorithm/robotics-algorithm-learning-guide.md) | 全模块学习指南（导读式，适合入门） |
| [`vision/yolo/coil-defect-obb/README.md`](vision/yolo/coil-defect-obb/README.md) | 视觉训练案例入口：任务、数据/权重边界与文档 |
| [`yolo-obb-workflow.md`](vision/yolo/coil-defect-obb/docs/yolo-obb-workflow.md) | YOLO OBB 方案：数据标注、基线训练、三分支按类路由与 ONNX 验证 |
| [`robots/tianyi25/README.md`](robots/tianyi25/README.md) | 机型卡：硬件、平台环境、关联案例 |
| [`greeting/README.md`](robots/tianyi25/cases/greeting/README.md) | 迎宾案例总览：包分层、数据流、常用启动入口 |
| [`接口契约冻结表.md`](robots/tianyi25/cases/greeting/接口契约冻结表.md) | 接口名 / 字段 / QoS / 语义 / 状态机 |
| [`greeting_ws/README.md`](robots/tianyi25/cases/greeting/greeting_ws/README.md) | 实机操作指南：环境、编译、启动、一键触发、调试 |
| [`robots/README.md`](robots/README.md) | 机型与机器人案例的目录约定、可放 / 不可放内容 |
| [`vision/README.md`](vision/README.md) | 视觉案例的目录约定与数据/权重入库边界 |
| [`docs/adding-a-project.md`](docs/adding-a-project.md) | 新增案例 / 机型 / 库的规范、脚手架用法与知识产权自检 |
| [`NOTICE`](NOTICE) | 版权与来源声明 |
| [`.github`](.github/) | 提交前会跑什么、issue / PR 怎么写 |

## 🗺 路线图

见 [CHANGELOG.md](CHANGELOG.md) 了解已完成的内容。近期方向：

- [ ] **v0.2**：`robotics_algorithm` 发布到 PyPI，补齐类型标注与 API 文档
- [ ] 继续把迎宾案例中可复用的部分下沉到 `packages/`
- [ ] 补充性能基准与更多 doctest 示例
- [ ] 补充首个 `vision/opencv/` 案例与视觉训练脚本
- [x] 英文 README（[README.en.md](README.en.md)）

欢迎在 [Issues](https://github.com/CGmoke/robot-forge/issues) 里认领或提新需求。

## 🤝 贡献

欢迎任何形式的参与：报 bug、修文档、加测试、提新模块。

- 提交前请读 [CONTRIBUTING.md](CONTRIBUTING.md)
- **加新案例 / 新机型**请先看 [docs/adding-a-project.md](docs/adding-a-project.md) —— 特别是知识产权自检；可用 `python3 tools/scaffold.py` 生成骨架
- 不确定要不要做，先开个 [Issue](https://github.com/CGmoke/robot-forge/issues) 聊，避免白写

## ⭐ 如果它帮到了你

点个 **Star** 是最直接的支持 —— 不改变任何代码，但能让更多人搜到 RobotForge，
也让维护者有动力继续把实机工程里可复用的部分下沉成库。

[![Star this repo](https://img.shields.io/badge/%E2%AD%90_Star_this_repo-blue?style=flat-square)](https://github.com/CGmoke/robot-forge/stargazers)

## 📄 协议

本项目采用 [Apache License 2.0](LICENSE)。仓库内容均为原创、不含第三方资产，详见 [NOTICE](NOTICE)。

# 变更记录

本文件记录本项目所有值得注意的变更。
格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### 新增

- `vision.obb_routing`：OBB 候选的按类路由与条件加权，附音圈缺陷检测案例、合成示例、ONNX 路由对照脚本及单元测试

- 仓库根 `README.md`：定位、模块索引、快速开始、结构说明、文档索引与路线图
- [`NOTICE`](NOTICE)：版权与来源声明
- `CONTRIBUTING.md`、`CHANGELOG.md`、`.github/` 下的 CI 与 issue / PR 模板
- `docs/adding-a-project.md`：monorepo 新案例 / 新机型 / 复用库接入规范（含**知识产权自检**与脚手架用法）
- `robots/README.md`、`robots/tianyi25/README.md`、`vision/README.md`、`vision/yolo/README.md`、`vision/opencv/README.md`：新目录约定与自动生成的案例索引
- `templates/` 与 `tools/`：`scaffold.py`（生成案例 / 机型骨架）、`catalog.py`（刷新 README 索引）、`check.py`（结构 / 链接 / 绝对路径 / 权重入库检查）
- `vision/yolo/coil-defect-obb`：音圈缺陷 OBB 视觉案例入口、模型登记说明与方案文档
- `.github/workflows/repo-check.yml`：仓库结构与案例索引检查

### 移除

- `projects/` 顶层目录（机器人工程迁移至 `robots/<robot>/cases/<case>/`，视觉内容迁移至 `vision/`）
- 提交大文件/权重与原始数据的默认放行：`.gitignore` 明确忽略 `datasets/`、`**/runs/`、权重扩展名

### 变更

- **目录重构为“按归属分层”**：`packages/`（复用库）/ `robots/`（机型与机器人案例）/ `vision/`（按 `yolo`、`opencv` 工具链组织的机型无关视觉案例）
- `projects/tianyi25/greeting` → `robots/tianyi25/cases/greeting`，`greeting` 增加 `case.yaml`；机型卡补充至 `robots/tianyi25/README.md`
- `yolo-obb-workflow.md` → `vision/yolo/coil-defect-obb/docs/`，运行时 OBB 路由仍保留在 `packages/robotics_algorithm/vision/`
- 清理包内文档中的个人绝对路径与旧目录链接，`greeting_autostart.sh` 默认工作空间改为按脚本位置推导
- **目录重构为 monorepo 布局**：`algorithm_template_model/` → `packages/reusable_model/`
- `packages/reusable_model` 改为标准 **src 布局**（`src/reusable_model/`），
  `pyproject.toml` 的 `packages.find` 与 `pytest` 的 `pythonpath` 同步修正
- `pyproject.toml` 描述与包 docstring 去除内部项目代号，改为通用描述

### 修复

- **修复 `reusable_model` 无法导入、测试全部失败的回归**：目录曾被改名为
  `algorithm_template_model`，但包名、`import`、`pyproject.toml`、`conftest.py` 仍指向
  `reusable_model`，导致 12 个测试模块全部 collection error、`pip install -e .` 找不到包。
  现在 **128 个测试全部通过**，setuptools 可正确发现 9 个包。

## [0.1.0] - 2026-10-08



### 新增

- 天轶 2.5 人形机器人迎宾项目程序

- 可复用 Python 构建块库（几何 / 栅格 / 运动 / 视觉 / IO / 跟踪 / 硬件 / 运行时）
- Apache-2.0 许可证

[Unreleased]: https://github.com/CGmoke/robot-forge/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/CGmoke/robot-forge/releases/tag/v0.1.0

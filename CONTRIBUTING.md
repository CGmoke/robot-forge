# 贡献指南

感谢你的兴趣！这份文档说明**怎么提**以及**我们看什么**。

## 你可以做的四件事

| 类型 | 入口 | 说明 |
| --- | --- | --- |
| 🐛 报 bug | [Bug report](https://github.com/CGmoke/robot-forge/issues/new?template=bug_report.yml) | 请带上复现命令、期望结果、实际结果、环境版本 |
| 💡 提需求 | [Feature request](https://github.com/CGmoke/robot-forge/issues/new?template=feature_request.yml) | 说清"要解决什么问题"，而不是"要加什么函数" |
| 🤖 加新案例 / 新机型 | [New case / robot](https://github.com/CGmoke/robot-forge/issues/new?template=new_project.yml) | **先读 [docs/adding-a-project.md](docs/adding-a-project.md)**，可用 `tools/scaffold.py` 生成骨架 |
| 🔧 提 PR | 直接开 PR | 小改动（文档、修错别字）可以直接提；大改动请先开 issue 对齐 |

不确定要不要做，**先开 issue 聊**，避免白写。

## 开发流程

```bash
# 1) fork 后克隆
git clone git@github.com:<你的用户名>/robot-forge.git
cd robot-forge

# 2) 建分支：feat/  fix/  docs/  refactor/  build/  test/
git checkout -b feat/add-xxx

# 3) 本地验证（提交前必须过）
cd packages/robotics_algorithm && python -m pytest -q && cd ../..
python3 tools/catalog.py --check
python3 tools/check.py
```

- 机器人案例（`robots/<robot>/cases/<case>/`）的验证：在该案例 README 给出的工作空间内
  `colcon build` 并按其说明启动、验证；无真机的案例需给出静态验证方式
- 视觉案例（`vision/<toolkit>/<case>/`）的验证：优先在 `tests/` 或 README 给出可复现命令；
  无数据/权重的案例至少保证 `case.yaml`、文档链接与 `tools/check.py` 通过

## ⚠️ 提交前必过的知识产权自检

这是本仓库的**硬性门槛**，不通过的内容一律不接受：

- ❌ **不得**提交机器人厂商交付的模型资产（URDF / STL / CAD / 网格文件）
- ❌ **不得**提交从厂商 SDK、厂商网盘、竞品仓库拷出的任何文件
- ❌ **不得**提交许可证不明的代码、模型、权重或数据集（原始数据与权重本体不入 Git）
- ✅ 提交第三方内容时，必须同时说明**来源**与**许可协议**，且许可需与 Apache-2.0 兼容
- ✅ 由第三方数据推导出的文件（例如按包围盒生成的几何），请在 PR 里说明推导方式
- ⚠️ Ultralytics YOLO 系列为 AGPL-3.0，其源码与官方预训练权重不得提交进仓库，只能作为外部训练环境依赖

你写的代码属于你（或你的单位）。**不确定某份文件能不能提交，就在 issue 里先问**，
不要先传再说。背景见 [`NOTICE`](NOTICE) —— 本仓库因为这条原则，把一个已经做完、
构建验证通过的完整仿真项目整体移出了公开仓库。

## 提交信息规范

本仓库使用 [Conventional Commits](https://www.conventionalcommits.org/)，与已有历史保持一致：

```
feat: 新增 xxx 功能
fix: 修复 xxx 问题
docs: 更新 xxx 文档
refactor: 重构 xxx
build: 调整构建/依赖
test: 补充 xxx 测试
```

一条提交只做一件事。避免 `update`、`修改` 这类无信息量的描述。

## PR 检查清单

PR 模板会自动带上这份清单，请逐条确认：

- [ ] 本地测试通过（`cd packages/robotics_algorithm && python -m pytest`）
- [ ] `python3 tools/catalog.py --check` 与 `python3 tools/check.py` 通过
- [ ] 新功能带测试，修 bug 带回归测试
- [ ] 文档已同步（README / 视觉模型卡等受影响文档已更新；索引由 `tools/catalog.py` 生成）
- [ ] 没有提交绝对路径、私有数据、密钥、`build/` `install/` `log/`、`datasets/`、`runs/`、权重等产物
- [ ] 已通过上面的**知识产权自检**

## 代码规范

### Python

- 硬依赖只允许标准库 + `numpy`；重依赖（`opencv` / `pyserial` / `PyYAML`）**惰性导入**，不装也能用其余部分
- 不使用 `print()`，统一 `logging.getLogger(__name__)`
- 不写绝对路径、不读环境变量、不依赖任何具体项目的配置 —— `packages/` 下的代码必须与项目解耦
- 公开 API 写 `参数 / 返回 / 异常` 格式的 docstring，并尽量附可执行 doctest

### ROS 2（适用于 `robots/<robot>/cases/` 下的机器人案例）

- `package.xml` 依赖完整且用 `exec_depend`（避免未安装时 CMake `find_package` 失败）
- launch 参数一律给默认值并写进 README 的参数表
- 每个功能包一个 `README.md`：定位、依赖、构建、运行、话题/TF、排错
- 🔴 `install(DIRECTORY ...)` 里列出的目录必须真实存在 —— 引用不存在的目录会让
  `colcon build` 在安装阶段失败（本项目踩过两次：`models/` 与 `meshes/`）

### 文档

- 以中文为主，关键位置补英文摘要
- 命令必须**可直接复制执行**，并给出"怎么确认成功了"

## 不接受的内容

- 与机器人 / 视觉开发无关的代码或资源
- 无许可证或与 Apache-2.0 不兼容的第三方代码、模型、网格、权重资源
- 只有一次大提交、无法复现的"代码倾倒"
- 直接提交二进制大文件（网格资源请说明来源与许可；数据集与权重走 Release / 外部存储并在 README 或 manifest 中登记）

## 行为准则

保持专业与友善：讨论技术，不攻击个人。任何形式的骚扰、歧视性言论会被直接移出讨论。

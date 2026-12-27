<!-- 标题建议：<类型>(<范围>): <一句话>   例如：fix(robotics_algorithm): 修复 gridmap 距离场边界越界 -->

## 这个 PR 做了什么

<!-- 一两句话说清动机和结果，不要只贴 diff -->

关联 issue：Closes #

## 改动类型

- [ ] 🐛 Bug 修复
- [ ] ✨ 新功能
- [ ] 📖 文档
- [ ] ♻️ 重构（不改变行为）
- [ ] 🔧 构建 / CI / 依赖
- [ ] 🤖 新增机器人案例 / 机型
- [ ] 👁 新增视觉案例

## 验证方式

<!-- 你是**怎么确认**它是对的？贴命令和实际输出，不要只写"本地测过" -->

```bash

```

## 检查清单

- [ ] 本地测试通过（`cd packages/robotics_algorithm && python -m pytest`）
- [ ] `python3 tools/catalog.py --check` 与 `python3 tools/check.py` 通过
- [ ] ROS 2 改动已 `colcon build` 通过，且启动过相关 launch（视觉案例已按 README 复现验证或说明只能静态验证）
- [ ] 新功能带测试；修 bug 带能复现原问题的回归测试
- [ ] 受影响的 README / 模型卡 / 文档已同步更新；索引由 `tools/catalog.py` 生成
- [ ] 新案例 / 机型已按 [docs/adding-a-project.md](../docs/adding-a-project.md) 自检
- [ ] `CHANGELOG.md` 已更新（重大新增 / 变更时）
- [ ] 没有提交绝对路径、密钥、私有数据、`build/` `install/` `log/`、`datasets/`、`runs/` 或权重文件
- [ ] 原始数据集、训练产物与模型权重未入库；权重仅在 Release / 外部存储，并已在 manifest 中登记

## 备注

<!-- 破坏性变更、需要 reviewer 特别关注的点、后续 TODO -->

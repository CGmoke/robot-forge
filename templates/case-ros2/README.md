# {{TITLE}}（{{CASE_ID}}）

{{SUMMARY}}

- **所属机型**：[`{{ROBOT_ID}}`](../../README.md)
- **状态**：`{{STATUS}}`
- **规范**：[`docs/adding-a-project.md`](../../../../docs/adding-a-project.md)

## 快速开始

```bash
# 1) 依赖
# 2) 构建（在案例工作空间内）
# 3) 运行
```

**怎么确认它是好的**：给出可复制的验证命令与期望输出（话题频率、TF 连通、日志关键字等）。

## 目录结构

```
{{CASE_ID}}/
├── case.yaml
├── README.md
├── docs/  assets/
├── scripts/
└── ros2_ws/src/<pkg>/
```

## 已知边界

- 在什么环境下测过、什么没做、什么不该用。

## 相关文档

- [`docs/adding-a-project.md`](../../../../docs/adding-a-project.md)
- [`robots/{{ROBOT_ID}}/README.md`](../../README.md)

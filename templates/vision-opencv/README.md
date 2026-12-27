# {{TITLE}}（{{CASE_ID}}）

{{SUMMARY}}

- **工具链**：`opencv`（[`vision/opencv/README.md`](../README.md)）
- **状态**：`{{STATUS}}`
- **规范**：[`docs/adding-a-project.md`](../../../docs/adding-a-project.md)

## 功能与输入输出

- 输入：待补充（图像 / 视频 / 相机流）
- 输出：待补充（检测框 / 分类结果 / 测量值）
- 关键参数：见 [`configs/`](configs/)

## 快速开始

```bash
# 给出可直接复制的运行命令与样例输入位置
```

**怎么确认它是好的**：写出验证方式、期望输出与测试命令。

## 目录结构

```
{{CASE_ID}}/
├── case.yaml
├── README.md
├── configs/
├── src/
├── scripts/
├── tests/  docs/  assets/
```

## 数据与模型边界

- 原始图片 / 视频数据集不入库；少量脱敏示例可放 `assets/`
- 若产出 `.onnx` / `.xml` 等模型或参数文件，按 `models/<version>/manifest.yaml` 登记，不提交二进制本体

# robots/ —— 机器人机型与案例

> 📖 **本目录是公开可见的。** GitHub 没有「某个目录只有我能看」这种设置 ——
> 仓库设为 public，里面的每个文件对所有人都可见。这里放的东西，等于公开发布。

本目录按**机型**组织：一台机器人一个目录，该机型相关的案例收在它下面的
`cases/` 里。新增机型只加 `robots/<robot-id>/`；新增机器人案例只加
`robots/<robot-id>/cases/<case-id>/`，互不打扰。

## 当前机器人案例

<!-- catalog:start -->
| 机型 | 案例 | 类型 | 状态 | 说明 |
| --- | --- | --- | --- | --- |
| `tianyi25` | [`greeting`](tianyi25/cases/greeting/README.md) | `ros2-deploy` | `hardware-required` | 酒店迎宾 / 引导 / 送别全流程，7 个 ROS 2 包的实机工程 |
<!-- catalog:end -->

## 目录约定

```
robots/
└── <robot-id>/                  # 机型，kebab-case，例如 tianyi25
    ├── README.md                # 必需：机型卡（硬件、平台环境、案例索引）
    ├── platform/                # 可选：同机型多案例共用的 ROS 2 包 / 驱动 / 接口
    └── cases/
        └── <case-id>/           # 案例，kebab-case
            ├── case.yaml        # 必需：案例元数据与入口声明
            ├── README.md        # 必需：案例入口文档
            ├── docs/  assets/   # 可选：长文档与演示图
            └── ...              # 工作空间、脚本、测试
```

## 归属与依赖规则

- **机型案例只能依赖本机型的 `platform/` 与 `packages/`**，禁止依赖其他机型或其他案例的源码
- 同一机型多个案例共用的代码，下沉到 `robots/<robot-id>/platform/`；跨机型共用再下沉到 `packages/`
- `platform/` **按需出现**，只有一个案例时不提前建空壳
- `case.yaml` 里不重复写机器人字段 —— 机型归属由目录路径决定
- **模型资产与第三方数据不入库**：厂商 URDF / STL / CAD / 网格、许可证不明的权重与数据集一律不得提交；详见 [`docs/adding-a-project.md`](../docs/adding-a-project.md)

## 新增方式

```bash
# 新增机器人案例（自动生成到 robots/<robot-id>/cases/<case-id>/）
python3 tools/scaffold.py case <case-id> --robot tianyi25 --kind ros2-deploy
```

完整规范、案例 README 模板与知识产权自检见
[`docs/adding-a-project.md`](../docs/adding-a-project.md)。

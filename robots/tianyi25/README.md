# 天轶 2.5（Tianyi 2.5 / tianyi25）

天轶 2.5（Tianyi 2.5，仓库目录 `tianyi25`）人形机器人的机型卡。这里记录该机型的平台环境与关联案例；具体案例的
运行说明以各案例自己的 README 为准。

## 硬件与平台环境

| 项 | 说明 |
| --- | --- |
| 本体 | 天轶 2.5 人形机器人（上半身头 / 双臂 / 腰 + 移动底盘） |
| 系统 | Ubuntu 24.04（x86_64） |
| ROS | ROS 2 Jazzy（`/opt/ros/jazzy`） |
| 平台环境 | 厂商随设备提供（例如 `/home/nvidia/xos`，提供 `ros2_bridge_msgs` / `bodyctrl_msgs` / `interaction_msgs`）；**不在本仓库内分发** |
| 底盘 | knewbots 固件 REST API，默认 `http://192.168.11.10:9090` |
| 模型资产 | 厂商 URDF / STL 等模型资产不在本仓库，见 [`NOTICE`](../../NOTICE) |

## 案例

<!-- catalog:start -->
| 案例 | 类型 | 状态 | 说明 |
| --- | --- | --- | --- |
| [`greeting`](cases/greeting/README.md) | `ros2-deploy` | `hardware-required` | 酒店迎宾 / 引导 / 送别全流程，7 个 ROS 2 包的实机工程 |
<!-- catalog:end -->

## 机型共用层（platform/）

目前只有一个案例（`greeting`），暂不拆分机型共用层。等出现第二个案例时，把
`greeting_ws` 中多案例共用的接口、驱动与公共 bringup 下沉到本目录的 `platform/`，
再让各案例以 overlay 方式依赖它。

## 相关文档

- [`greeting` 迎宾案例](../../robots/tianyi25/cases/greeting/README.md)
- [新增案例规范](../../docs/adding-a-project.md)

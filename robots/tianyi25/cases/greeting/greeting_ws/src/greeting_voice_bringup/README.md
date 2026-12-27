# greeting_voice_bringup

天轶 2.5 实机**语音交互模式**一键启停与只读巡检运维包。

## 定位与设计原则

- **走控制面而非进程面**：通过调用平台 `orchestrator_node` 暴露的幂等服务
  `/intelligent_interaction/interactive/state`（`interaction_msgs/srv/InstructionService`，
  `cmd='start'/'stop'`）切换语音交互模式，避免直接 `kill`/`restart` 具备
  `Restart=on-failure` 自愈能力的平台服务而引发状态不一致或 systemd `start-limit-hit`。
- **无节点脚本包**：采用 `ament_python` + `packages=[]`，只安装可执行脚本与配置，不引入常驻 ROS 节点。
- **职责边界（明确不做什么）**：
  - 不管理平台服务生命周期（开机自启与崩溃自愈交由平台维护）；
  - 不启动仿真、不执行 `colcon build`；
  - 不自动执行 `sudo`，仅在预检失败时给出修复命令建议；
  - 不绕过状态机直接向 `/intelligent_interaction/lyre/enable` 等话题发布指令。

## 依赖

- `ros2cli`（运行期调用 `ros2 node list` / `ros2 service list` / `ros2 service call`）
- 实机平台环境：提供 `interaction_msgs`（默认位于 `/home/nvidia/xos/setup.bash`，可通过环境变量覆盖）
- 系统工具：`systemctl`、`pgrep`、`ss`、`timeout`

## 编译与测试

### 在工作空间编译（实机或已安装 ROS 2 Jazzy 环境）

```bash
source /opt/ros/jazzy/setup.bash
cd robots/tianyi25/cases/greeting/greeting_ws
colcon build --symlink-install --packages-select greeting_voice_bringup
source install/setup.bash
```

### 无真机单元测试

单测通过临时目录 mock `systemctl` / `pgrep` / `ros2` / `ss` 并注入假 `setup.bash`，可在无硬件环境下验证核心分支与退出码：

```bash
python3 -m pytest -v robots/tianyi25/cases/greeting/greeting_ws/src/greeting_voice_bringup/test/test_ctl_smoke.py
```

## 使用方式

```bash
# 开启语音交互模式（先执行分级预检，再调用控制服务）
ros2 run greeting_voice_bringup voice_interaction_ctl.sh start

# 关闭语音交互模式
ros2 run greeting_voice_bringup voice_interaction_ctl.sh stop

# 临时维护：停止 3 个用户级交互服务（仅维护用，开机/崩溃后会自启）
ros2 run greeting_voice_bringup voice_interaction_ctl.sh stop --services

# 只读巡检（服务状态、模式状态、核心节点）
ros2 run greeting_voice_bringup voice_interaction_ctl.sh status
```

### 语义化退出码

| 退出码 | 含义 | 说明 |
| --- | --- | --- |
| `0` | 成功 | 命令正常完成 |
| `1` | 预检失败 | 环境、服务、音频栈、节点或控制服务不满足要求 |
| `2` | 切换失败 | 控制服务未返回 `success=True` |
| `3` | 用法错误 | 缺少参数或传入未知子命令 |

## 配置与环境变量

超时时间遵循三级优先级：**环境变量 `VOICE_MODE_TIMEOUT_S` > `config/bringup.yaml` > 脚本默认值（`30`）**。

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `VOICE_MODE_TIMEOUT_S` | `30`（或 `bringup.yaml`） | 调用控制服务的超时秒数 |
| `VOICE_SVC_STATE` | `/intelligent_interaction/interactive/state` | 交互模式控制服务名 |
| `VOICE_ORCH_LOG_DIR` | `/opt/PARTITIONS/entry/intelligent_interaction/interaction_orchestrator/log` | 仅 `status` 用于读取最近一次模式切换记录 |
| `VOICE_ROS_SETUP` | `/opt/ros/jazzy/setup.bash` | ROS 2 环境脚本路径 |
| `VOICE_XOS_SETUP` | `/home/nvidia/xos/setup.bash` | 平台消息空间环境脚本路径 |

## 常见问题排查

| 现象 | 原因 | 处理方式 |
| --- | --- | --- |
| 服务无法拉起，提示 `start-limit-hit` | 反复 `kill`/`restart` 触发 systemd 限流 | 先 `systemctl --user reset-failed <服务名>`，平时改用 `stop`/`start` 切换模式 |
| SSH 远程执行报 `Failed to connect to bus` | 非登录 shell 缺少 `XDG_RUNTIME_DIR` | 脚本已自动回填 `/run/user/$(id -u)`；如仍失败检查 `loginctl` 会话状态 |
| `PipeWire 音频栈未运行` | `pipewire` 或 `wireplumber` 未启动 | `systemctl --user restart pipewire wireplumber` |
| `ROS_LOG_DIR` 指向非预期目录 | 平台 `setup.bash` 可能会覆盖环境变量 | 脚本已在 `source` 之后重新固定到 `/tmp/ros_log` 与 `/tmp/ros_home` |

## 已知边界

- 依赖天轶 2.5 实机平台提供的 `interaction_msgs`、`systemd --user` 服务与 `proc_manager`；无真机环境无法执行端到端语音唤醒联调，仅能通过 `test_ctl_smoke.py` 验证脚本逻辑与异常分支。
- 本包**不**被其他 6 个迎宾包依赖，也不包含任何厂商模型、SDK 文件或内部配置。

#!/usr/bin/env bash
# ==============================================================================
# greeting_autostart.sh —— 迎宾动作栈开机自启动入口（由 systemd 调用）
#
# 启动内容（greeting_teleop/greeting_bringup.launch.py）：
#   1) greeting_body          motion_server             /greeting/play_motion 动作服务端（臂/头/腰）
#   2) greeting_teleop        joy_mapper                /sbus_data/event 按键 -> /greeting/panel_command
#   3) greeting_teleop        panel_command_bridge      /greeting/panel_command -> /greeting/play_motion
#   4) greeting_teleop        flow_command_bridge       /greeting/panel_command -> /greeting/control_cmd
#   5) greeting_voice         speak_action_server       /greeting/speak 动作服务端（编排层语音播报）
#   6) greeting_voice         simple_action_voice_node  平台「简单动作模式」语音播报（H 右 + 连按 B×N + 短按 A）
#   7) greeting_orchestrator  orchestrator_node         讲稿状态机（动作 + 语音同步）
#
#   launch 开关：with_orchestrator:=false 只保留动作快捷键与语音节点；with_voice:=false
#   关闭 /greeting/speak 服务端；with_simple_action_voice:=false 关闭简单动作模式语音。
#
# 手柄操作（当前映射见 src/greeting_teleop/config/teleop_map.yaml）：
#   · 先拨 E 三档开关激活组合键（上电后须先拨动一次），再按 A/B/C/D：
#       E 拨「上」+ A/B/C/D = 第 1/2/3/4 段；E 拨「下」+ A/B/C = 第 5/6/7 段。
#     分段键下发 goto:<段号>，只播该段，播完回 IDLE，不续播。
#   · H 右 = stop：常驻安全键，随时中止并回 IDLE。当前映射未配置 guards.release，
#     故 E 离开档位不会自动中止动作，需要中止时按 H 右。
#   · 若希望开机后无需先拨 E：删除 teleop_map.yaml 的 guards 段，并把命令写进
#     常驻按键表 keys:（例如 a: motion:<动作名>）。
#   · 平台自检未完成（robot_status != Running）时按 A 键启动自检；自检完成后
#     robot_control 才使能，/arm/cmd 才有订阅者，动作才可能被执行。
#
# 环境变量（均可选，未设置时取默认值）：
#   GREETING_WS                 工作空间根，默认脚本所在工作空间（scripts/ 的上一级）
#   GREETING_SPEED_LIMIT        动作速度上限，默认 0.7（硬约束 ≤0.7）
#   GREETING_ARM_CURRENT        手臂电流上限(A)，默认 5.0
#   GREETING_REQUIRED_GROUPS    硬预检通道分组，默认 ['arm']
#   GREETING_BRIDGE_SPEED_SCALE 手柄触发动作速度缩放，默认 0.5
#   GREETING_LOG_DIR            日志/锁文件目录，默认 <GREETING_WS>/log
#   GREETING_EXTRA_ARGS         附加 launch 参数（原样拼到命令行末尾）
#
# 手动调试运行：
#   bash robots/tianyi25/cases/greeting/greeting_ws/scripts/greeting_autostart.sh
# ==============================================================================

set -o errexit      # 任一命令失败立即退出，由 systemd 的 Restart=always 重新拉起
set -o nounset      # 引用未定义变量即报错，避免空值拼进 launch 参数
set -o pipefail     # 管道中任一环节失败即视为整体失败

# 路径：均支持环境变量覆盖，便于跨机器/现场复用
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_WS="$(cd "${SCRIPT_DIR}/.." && pwd)"
WS="${GREETING_WS:-${DEFAULT_WS}}"
ROS_SETUP="/opt/ros/jazzy/setup.bash"
XOS_SETUP="/home/nvidia/xos/setup.bash"
WS_SETUP="${WS}/install/setup.bash"
LOG_DIR="${GREETING_LOG_DIR:-${WS}/log}"

# 运行参数：透传给 greeting_bringup.launch.py。
SPEED_LIMIT="${GREETING_SPEED_LIMIT:-0.7}"
ARM_CURRENT="${GREETING_ARM_CURRENT:-5.0}"
REQUIRED_GROUPS="${GREETING_REQUIRED_GROUPS:-['arm']}"
BRIDGE_SPEED_SCALE="${GREETING_BRIDGE_SPEED_SCALE:-0.5}"
EXTRA_ARGS="${GREETING_EXTRA_ARGS:-}"

# log —— 统一日志出口：一律写 stderr，避免污染 ros2 launch 的 stdout。
log() { printf '[greeting-autostart] %s\n' "$*" >&2; }

# source_env —— 加载 ROS/平台环境脚本。
# ROS 与厂商 setup.bash 会引用未定义变量，source 期间必须临时关闭 nounset。
source_env() {
    set +o nounset
    # shellcheck disable=SC1090
    source "$1"
    set -o nounset
}

# ---------------------------------------------------------------- 单实例保护
# 双实例会产生重复的 /arm|/head|/waist/cmd 发布者，导致电机指令互相打架，必须拦住。
mkdir -p "$LOG_DIR" 2>/dev/null || true    # 目录不可写时不中断，后续退化为警告
LOCK_FILE="${LOG_DIR}/greeting_autostart.lock"
# 先探测锁文件可写：跨用户权限不足时（如 systemd 以 root、手动以普通用户运行）
# 不阻塞启动，仅跳过单实例保护。
if : >>"$LOCK_FILE" 2>/dev/null; then
    # fd 9 随进程生命周期持有，进程退出时由内核释放，锁随之失效
    exec 9>>"$LOCK_FILE"
    if ! flock -n 9; then
        log "已有实例在运行（锁 ${LOCK_FILE}），本次启动放弃"
        exit 1
    fi
else
    log "警告：无法创建锁文件 ${LOCK_FILE}（跨用户权限），跳过单实例保护"
fi

# ---------------------------------------------------------------- 环境加载
# 工作空间必须已编译；加载顺序固定：ROS 底座 -> 平台 SDK -> 本项目（后者覆盖前者）。
if [ ! -f "${WS_SETUP}" ]; then
    log "错误：未找到 ${WS_SETUP}"
    log "请先编译：source ${XOS_SETUP} && cd ${WS} && colcon build --symlink-install"
    exit 1
fi

# shellcheck disable=SC1090
source_env "${ROS_SETUP}"
log "已 source ${ROS_SETUP}"

# 平台 SDK 提供 bodyctrl_msgs / ros2_bridge_msgs；缺失时仅告警，不阻断启动
if [ -f "${XOS_SETUP}" ]; then
    source_env "${XOS_SETUP}"
    log "已 source ${XOS_SETUP}（平台消息包 bodyctrl_msgs / ros2_bridge_msgs）"
else
    log "警告：未找到 ${XOS_SETUP}，实机平台消息包可能缺失"
fi

source_env "${WS_SETUP}"
log "已 source ${WS_SETUP}"

# journald 下关闭 ANSI 颜色，日志更干净。
export RCUTILS_COLORIZED_OUTPUT="${RCUTILS_COLORIZED_OUTPUT:-0}"
# ROS_DOMAIN_ID / RMW_IMPLEMENTATION 不在此处设置：与平台进程保持一致
# （未设置即默认域 0 + rmw_fastrtps_cpp）。

log "启动迎宾动作栈：speed_limit=${SPEED_LIMIT} arm_current=${ARM_CURRENT}"
log "required_groups=${REQUIRED_GROUPS} bridge_speed_scale=${BRIDGE_SPEED_SCALE}"

# ---------------------------------------------------------------- 启动
# 用 exec 让 ros2 launch 取代当前 shell：systemd 直接管理主进程，退出即触发重启。
# ${EXTRA_ARGS} 不加引号是有意为之：按空格拆分为多个 launch 参数。
# shellcheck disable=SC2086
exec ros2 launch greeting_teleop greeting_bringup.launch.py \
    "speed_limit:=${SPEED_LIMIT}" \
    "arm_current:=${ARM_CURRENT}" \
    "required_groups:=${REQUIRED_GROUPS}" \
    "bridge_speed_scale:=${BRIDGE_SPEED_SCALE}" \
    ${EXTRA_ARGS}

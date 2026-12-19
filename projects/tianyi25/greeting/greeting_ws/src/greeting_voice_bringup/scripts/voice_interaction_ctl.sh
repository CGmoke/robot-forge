#!/usr/bin/env bash
# voice_interaction_ctl.sh — 语音交互模式一键启动（start/stop/status）
#
# 只切换平台内置语音交互系统的"模式开关"，走状态机正规路径：
#   调用 orchestrator 的 /intelligent_interaction/interactive/state 服务
#   （interaction_msgs/srv/InstructionService，cmd='start'/'stop'，幂等）。
#   orchestrator 处理后发布 /intelligent_interaction/lyre/enable →
#   audio_aiui 开始/停止唤醒与 ASR。
#
# 不管理平台服务生命周期（服务开机自启、崩溃自愈）；不启动仿真；不构建。
#
# 退出码：0 成功 / 1 预检失败 / 2 切换失败 / 3 用法错误
set -euo pipefail

ROS_SETUP_BASH=${VOICE_ROS_SETUP:-/opt/ros/jazzy/setup.bash}
XOS_SETUP_BASH=${VOICE_XOS_SETUP:-/home/nvidia/xos/setup.bash}
SVC_STATE=${VOICE_SVC_STATE:-/intelligent_interaction/interactive/state}
HEALTH_TIMEOUT_S=30
ORCH_LOG_DIR=${VOICE_ORCH_LOG_DIR:-/opt/PARTITIONS/entry/intelligent_interaction/interaction_orchestrator/log}
USER_SERVICES=(intelligent_interaction_interaction_orchestrator
               intelligent_interaction_kaiwu_agent
               intelligent_interaction_adaptive_tts)

log()  { echo "[$(date +%H:%M:%S)] $*"; }
fail() { local code=${2:-1}; echo "[FAIL] $1" >&2; exit "$code"; }

usage() { echo "用法: $0 {start|stop|status}  （stop 支持 --services 维护选项）"; exit 3; }

setup_env() {
  export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
  export PYTHONDONTWRITEBYTECODE=1
  # ROS/xos 的 setup.bash 在 nounset 下会因未定义变量报错，临时关闭
  set +u
  if ! source "$ROS_SETUP_BASH" 2>/dev/null; then
    set -u
    fail "无法加载 $ROS_SETUP_BASH"
  fi
  # interaction_msgs（InstructionService）在 xos 空间，控制接口必需
  if ! source "$XOS_SETUP_BASH" 2>/dev/null; then
    set -u
    fail "无法加载 $XOS_SETUP_BASH（控制服务需要 interaction_msgs）"
  fi
  set -u
  # 避免被平台 setup 改写，固定 ROS 日志目录到 /tmp
  export ROS_LOG_DIR=/tmp/ros_log ROS_HOME=/tmp/ros_home
  # 配置文件（源码树 ../config 或 install 的 share/ 下），扁平 key: value
  local cfg val
  local candidates=("$(dirname "$(realpath "$0")")/../config/bringup.yaml")
  if [[ -n "${AMENT_PREFIX_PATH:-}" ]]; then
    candidates+=("${AMENT_PREFIX_PATH%%:*}/share/greeting_voice_bringup/config/bringup.yaml")
  fi
  for cfg in "${candidates[@]}"; do
    if [[ -f "$cfg" ]]; then
      val=$(grep -E '^health_timeout_s:' "$cfg" 2>/dev/null | awk '{print $2}' || true)
      [[ -n "$val" ]] && HEALTH_TIMEOUT_S="$val"
      break
    fi
  done
  HEALTH_TIMEOUT_S=${VOICE_MODE_TIMEOUT_S:-$HEALTH_TIMEOUT_S}
}

precheck() {
  local fatal=0
  for s in "${USER_SERVICES[@]}"; do
    systemctl --user is-active -q "$s" || { log "[FAIL] 用户服务 $s 未运行 → journalctl --user -u $s -n 50（限流则先 systemctl --user reset-failed）"; fatal=1; }
  done
  systemctl is-active -q proc_manager || { log "[FAIL] proc_manager 未运行 → sudo systemctl restart proc_manager"; fatal=1; }
  { pgrep -x pipewire >/dev/null && pgrep -x wireplumber >/dev/null; } \
    || { log "[FAIL] PipeWire 音频栈未运行 → systemctl --user restart pipewire wireplumber"; fatal=1; }
  local nodes
  nodes=$(ros2 node list 2>/dev/null || true)
  local n
  for n in /orchestrator_node /adaptive_tts /audio_aiui; do
    grep -qx "$n" <<<"$nodes" || { log "[FAIL] 节点 $n 缺失"; fatal=1; }
  done
  # 注意：管道里不能用 grep -q（提前退出会 SIGPIPE 杀掉 ros2，pipefail 误判失败）
  if ! ros2 service list 2>/dev/null | grep -x "$SVC_STATE" >/dev/null; then
    log "[FAIL] 控制服务 $SVC_STATE 不可用，orchestrator 未就绪"
    fatal=1
  fi
  if (( fatal )); then fail "预检未通过，按上述建议修复后重试"; fi
  grep -qx /kaiwu_agent <<<"$nodes" || log "[WARN] kaiwu_agent 未运行：唤醒可用，问答将无响应"
  ss -ltn 2>/dev/null | grep -q ':8000 ' || log "[WARN] 8000 端口未监听，kaiwu 将无法就绪"
}

# 调用控制服务（幂等）。$1=start/stop；返回 0=success=True
call_state() {
  local out
  out=$(timeout "$HEALTH_TIMEOUT_S" ros2 service call "$SVC_STATE" \
        interaction_msgs/srv/InstructionService "{cmd: '$1'}" 2>/dev/null) || true
  [[ "$out" == *'success=True'* ]]
}

# 当前模式状态（仅展示用）：以 orchestrator 日志最后一次切换记录为准
SWITCH_LOG_KEY='收到指令'
current_state() {
  local latest="" f line=""
  if [[ -d "$ORCH_LOG_DIR" ]]; then
    for f in "$ORCH_LOG_DIR"/*.log; do
      [[ -e "$f" ]] || continue
      if [[ -z "$latest" || "$f" -nt "$latest" ]]; then
        latest="$f"
      fi
    done
  fi
  if [[ -n "$latest" ]]; then
    line=$(grep -E "$SWITCH_LOG_KEY: (start，开启|stop，关闭)" "$latest" 2>/dev/null | tail -1 || true)
    [[ "$line" == *'start'* ]] && { echo true; return; }
    [[ "$line" == *'stop'* ]] && { echo false; return; }
  fi
  echo unknown
}

cmd_start() {
  setup_env
  precheck
  log "调用控制服务：$SVC_STATE cmd=start"
  if call_state start; then
    log "[OK] 语音交互模式已启动：说出唤醒词即可问答"
  else
    fail "控制服务未返回 success=True → tail -f $ORCH_LOG_DIR/<最新日志> 排查" 2
  fi
}

cmd_stop() {
  if [[ "${1:-}" == "--services" ]]; then
    log "[WARN] 维护模式：停止 3 个 user 服务（Restart=on-failure，开机/崩溃会复活，仅临时维护用）"
    local s
    for s in "${USER_SERVICES[@]}"; do
      systemctl --user stop "$s" || log "[WARN] 停止 $s 失败"
    done
    log "[OK] 服务停止指令已下发"
    return 0
  fi
  setup_env
  log "调用控制服务：$SVC_STATE cmd=stop"
  if call_state stop; then
    log "[OK] 语音交互模式已关闭"
  else
    fail "控制服务未返回 success=True → tail -f $ORCH_LOG_DIR/<最新日志> 排查" 2
  fi
}

cmd_status() {
  setup_env
  local s state
  for s in "${USER_SERVICES[@]}"; do
    state=$(systemctl --user is-active "$s" 2>/dev/null || true)
    printf '%-55s %s\n' "$s" "${state:-unknown}"
  done
  state=$(systemctl is-active proc_manager 2>/dev/null || true)
  printf '%-55s %s\n' proc_manager "${state:-unknown}"
  printf '%-55s %s\n' voice_mode "$(current_state)"
  ros2 node list 2>/dev/null | grep -E 'orchestrator_node|adaptive_tts|kaiwu_agent|audio_aiui' \
    || log "[WARN] 存在缺失节点"
}

case "${1:-}" in
  start)  cmd_start ;;
  stop)   shift; cmd_stop "$@" ;;
  status) cmd_status ;;
  *)      usage ;;
esac

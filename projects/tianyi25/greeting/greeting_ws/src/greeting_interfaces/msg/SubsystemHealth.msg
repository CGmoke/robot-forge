std_msgs/Header header
bool robot_control_alive     # L1：robot_control 进程存活（/robot_state 有发布者）
bool arm_cmd_has_subscriber  # L2：/arm/cmd 有订阅者（动作命令不会被静默丢弃）
bool chassis_rest_ok         # L3：底盘 REST 可用（当前未监测，恒为 false）
bool audio_ok                # L4：语音链路入口（/greeting/speak 服务端）在线
bool script_version_ok       # L5：讲稿版本与审核版本一致
uint8 slam_status            # 0 正常 / 1 丢失 / 2 精度下降 / 3 异常 / 5 等待重定位 / 6 重定位中
uint8 dtc_level              # 0 OK / 1 INFO / 2 WARNING / 3 ERROR / 4 FATAL（当前未监测）
string detail                # 人类可读的健康摘要，便于现场定位

std_msgs/Header header
bool detected            # 是否检测到人员
float32 distance_m       # 最近人员距离(m)
float32 bearing_rad      # 方位角(rad)，相对机器人坐标系
int32 count              # 检测到的人员数量
float32 confidence       # 检测置信度 0.0~1.0

std_msgs/Header header
uint8 EVENT_LEADER_ARRIVED = 1   # 领导/来宾就位提示（仅提示，不自动接待）
uint8 EVENT_LEADER_LEAVE   = 2   # 人员离场提示
uint8 EVENT_MANUAL_START   = 3   # 人工触发开始接待
uint8 EVENT_END            = 4   # 本次接待结束
uint8 event_type                 # 事件类型，取上述常量
float32 distance_m               # 事件关联距离(m)，无意义时为 0
string source                    # 事件来源：perception | console | panel

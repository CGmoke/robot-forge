std_msgs/Header header
string raw_text          # 用户原始话语文本
string intent            # 意图：ask_topic | greeting | farewell | unknown
string slot_json         # 槽位 JSON，例: {"topic":"innovation_chain"}
float32 confidence       # 意图置信度 0.0~1.0

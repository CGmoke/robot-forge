# templates/ —— 脚手架模板

`tools/scaffold.py` 从这里复制骨架并替换 `{{PLACEHOLDER}}`：

| 模板 | 生成位置 | 入口 |
| --- | --- | --- |
| `case-ros2/` | `robots/<robot>/cases/<case>/` | `python3 tools/scaffold.py case <id> --robot <robot>` |
| `vision-yolo/` | `vision/yolo/<case>/` | `python3 tools/scaffold.py case <id> --toolkit yolo` |
| `vision-opencv/` | `vision/opencv/<case>/` | `python3 tools/scaffold.py case <id> --toolkit opencv` |
| `robot/` | `robots/<robot>/` | `python3 tools/scaffold.py robot <robot> --title ...` |

占位符：`{{CASE_ID}}` `{{TITLE}}` `{{SUMMARY}}` `{{KIND}}` `{{STATUS}}`
`{{ROBOT_ID}}` `{{TOOLKIT}}` `{{DATE}}`。

新增视觉工具链时，增加 `templates/vision-<toolkit>/` 与 `vision/<toolkit>/README.md` 即可。
不要手工修改已生成案例的目录层级；需要扩展模板时改这里，新案例自动生效。

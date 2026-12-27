# YOLO OBB 音圈缺陷检测：从单模型到三分支按类路由

这份分享聚焦一个具体工程问题：**如何在一个 ONNX 中组合三路 OBB 候选预测，
按预测类别选择分支，并对右焊盘杂铜使用带一致性条件的加权输出。**

方法由三个环节组成：先检查数据与标注并建立单模型基线，再组合对齐的候选预测，
最后验证路由计算与 ONNX 部署的一致性。配套提供 NumPy 实现、合成示例和测试，
便于将候选路由接入已有检测流程。

> English summary: A practical industrial OBB detection workflow combining label
> review, three-branch class routing, conditional blending and ONNX deployment.
> Includes a NumPy reference implementation and synthetic numerical verification.

## 1. 整体流程与模型接口

```text
标注检查 → 单模型训练 → 逐类评估 → 三分支预测 → 按类路由 → 旋转 NMS → 结果输出
```

| 环节 | 主要工作 | 输出 |
| --- | --- | --- |
| 数据准备 | 检查类别语义、旋转框和数据划分 | 固定版本的训练集与验证集 |
| 基线训练 | 以 YOLO11s-OBB 建立可比较的训练起点 | 权重、配置与逐类指标 |
| 候选组合 | 对齐三路候选，初选后按类别切换分支 | 完整的 OBB 候选张量 |
| 条件加权 | 右焊盘杂铜满足类别一致性时进行加权 | 几何与分数共同参与的候选输出 |
| 部署验证 | 检查预处理、路由计算和旋转 NMS | 可核对的预测结果 |

本文使用的 ONNX 接口为 float32 的 `images: [1, 3, 640, 640]` →
`output0: [1, 11, 8400]`，采用 opset 17。路由模块接收检测头已解码的候选，
不负责读取图像或执行检测网络。

配套文件包括[路由实现](../../../../packages/robotics_algorithm/src/robotics_algorithm/vision/obb_routing.py)、
[合成输入示例](../../../../packages/robotics_algorithm/examples/obb_routing_demo.py)、
[ONNX 路由对照脚本](../../../../packages/robotics_algorithm/examples/verify_obb_routing.py)和
[验证报告](../../../../packages/robotics_algorithm/src/robotics_algorithm/vision/obb-routing-verification.json)。

## 2. 数据和标注先于调参

本文采用以下类别顺序，训练、推理与部署时保持一致：

| ID | 名称 | 含义 |
| --- | --- | --- |
| 0 | `Normal_Coil` | 正常音圈 |
| 1 | `Coil_displacement` | 音圈偏移 |
| 2 | `Left_Pad_Stray_Copper` | 左焊盘杂铜 |
| 3 | `Right_Pad_Stray_Copper` | 右焊盘杂铜 |
| 4 | `Coil_Stray_Copper` | 音圈杂铜 |
| 5 | `Coil_missing` | 音圈缺失 |

建议先可视化每一类的旋转框，检查漏标、错类、框覆盖范围、四点顺序及归一化坐标。
Ultralytics OBB 标签一般采用 `class x1 y1 x2 y2 x3 y3 x4 y4`，
四个顶点按轮廓顺序排列，坐标归一化到图像宽高。不要把水平框标签直接当旋转框使用。

将同一工件、同一拍摄序列或高度相似的图像分到同一数据分组，再划分训练与验证集，
减少近重复图跨集合造成的乐观估计。固定验证样本清单与标注版本，检查训练集和验证集无交集。
验证标注只能依据原图与统一规则修订，不能依据预测结果选择性迎合模型；
修订后应以同一份新标注重新评估所有候选模型，且不得混用前后指标。

涉及左、右语义的类别尤其需要审查翻转增强：如果标签名称表示图像中的左右位置，
翻转后保持原类别可能造成语义冲突。先明确左右指代工件侧还是图像侧，再决定禁用翻转
或同步重映射类别；旋转增强也应按相同原则检查。

## 3. 建立固定基线，再逐项验证

建议以预训练 OBB 模型建立基线，保存完整配置、随机种子、训练/验证清单及权重摘要。
下列命令给出一个训练起点：`epochs=100`、`batch=8` 和 `seed=0` 为示例配置，
实际参数根据数据规模、显存和验证曲线调整。

```bash
# 独立实验环境；不属于 robotics_algorithm 的运行依赖
python -m venv .venv-yolo
source .venv-yolo/bin/activate
python -m pip install ultralytics==8.4.227 onnxruntime

# data.yaml 由读者按有权使用的数据集自行准备
# 左右类别的翻转语义尚未核实时，先关闭水平和垂直翻转
yolo obb train model=yolo11s-obb.pt data=data.yaml imgsz=640 rect=False epochs=100 batch=8 seed=0 fliplr=0 flipud=0 project=runs/obb name=baseline
```

成功标志是生成训练日志、`args.yaml` 与 `weights/best.pt`，且验证阶段能够输出六类指标。
预训练权重会由 Ultralytics 下载，使用者需自行遵守数据、工具和模型许可。

建议按以下顺序做对照实验，每次只改变一项：

1. **标注与样本问题**：先查每类误检、漏检及小目标，不用总 mAP 掩盖某类退化。
2. **输入分辨率**：若杂铜在缩放后只剩很少像素，比较更高输入尺寸；同时记录推理耗时和内存。
3. **增强强度**：根据真实成像条件测试亮度、尺度和旋转；避免生成不可能的缺陷外观或错误类别语义。
4. **容量与训练长度**：比较不同模型规模及训练时长，结合验证曲线判断欠拟合或过拟合。
5. **推理策略**：最后才测试融合、路由和阈值，避免数据问题被后处理掩盖。

每轮至少记录：数据/标注版本、权重 SHA-256、配置、逐类 AP、总体 mAP50–95、
mAP50、推理设备、输入尺寸、单图时延和模型大小。不要把单次小幅波动直接视为稳定提升。
公开验证集较小时，反复调参会过拟合；条件允许时，保留独立留出集或按工件分组交叉验证。

## 4. 核心方案：候选位置选优，再按类别路由

### 4.1 为什么考虑类别级组合

六个类别包含正常状态、整体位置偏移、缺失和局部杂铜，判断线索不同。
一个值得检验的假设是：训练版本之间可能存在逐类互补，单看总体 mAP 会掩盖差异。
因此可以先训练和评估独立候选模型，再用冻结的类别路由表组合候选预测。
类别路由表应在固定验证集上确定，再在独立数据上评估其泛化效果。
下文给出一套具体路由配置，用于说明计算过程与实现方式。

### 4.2 张量布局和初选

三路输出记为 P0、P1、P2，每路形状均为 `[B, 11, N]`。
11 个通道依次为 `[cx, cy, w, h, s0, s1, s2, s3, s4, s5, angle]`。
坐标已由检测头解码，类别分数已经过 Sigmoid；这里没有额外 objectness 通道。
本例 ONNX 接口的 B=1、N=8400，路由发生在置信度过滤与旋转 NMS 之前。

对每个候选位置 n，分别求三路的最高类别分数：

```text
q_m(n) = max_c P_m[4+c, n]
m*(n)  = argmax_m q_m(n)
S[:, n] = P_m*(n)[:, n]
k(n)   = argmax_c S[4+c, n]
```

分数相同时优先较小分支编号，类别分数相同时优先较小类别编号。
这里的“选优”只指置信度更高，不代表该候选一定更准确。

### 4.3 六类目标的路由配置

| 初选类别 k | 最终取出的完整候选向量 |
| --- | --- |
| 0 正常音圈 | 保留 S |
| 1 音圈偏移 | P0 |
| 2 左焊盘杂铜 | P1 |
| 3 右焊盘杂铜 | 满足下述一致性条件时取加权 W，否则保留 S |
| 4 音圈杂铜 | P2 |
| 5 音圈缺失 | 保留 S |

右焊盘分支先计算：

```text
W = (0.6 * P0 + 0.3 * P1) + 0.1 * P2
仅当 argmax(S的六类分数) == 3 且 argmax(W的六类分数) == 3 时，采用 W。
```

注意四个实现细节：

1. **取出的是完整 11 维候选**，包含框、六类分数和角度，并非只取该类的一个置信度。
2. **路由依据始终为初选 S 的类别**。例如初选为音圈偏移时改取 P0，即使 P0 自己预测左焊盘杂铜，
   也不会再次改取 P1。最终预测类别可能因此发生变化。
3. **加权作用于所有通道**，包括框坐标和角度；不是先匹配检测框再做 WBF。
4. **三个模型都需要执行**。路由选择输出，不节省检测分支计算量；单 ONNX 也不等于单模型成本。

```text
图像 → P0 ─┐
     → P1 ─┼→ 同一候选索引比较置信度 → 初选 S 和类别 k → 固定类别路由 → 输出
     → P2 ─┘                     └→ 加权 W → 右焊盘一致性判断 ─┘
```

### 4.4 可运行的参考实现

[obb_routing.py](../../../../packages/robotics_algorithm/src/robotics_algorithm/vision/obb_routing.py) 只依赖 NumPy，支持任意类别数及分支数；
本案例通过配置指定六类、三分支策略。它校验形状、dtype、有限值、概率范围、
路由索引和融合权重，不修改输入。

```python
from robotics_algorithm.vision.obb_routing import route_obb_predictions

# p0、p1、p2 为同一批图像、候选索引对齐的解码后输出
output = route_obb_predictions(
    [p0, p1, p2],
    class_routes=(None, 0, 1, None, 2, None),
    blend_class=3,
    blend_weights=(0.6, 0.3, 0.1),
)
# 下一步由调用方做置信度过滤、旋转 NMS 和原图坐标还原
```

无需数据或权重即可运行合成示例，命令在 `packages/robotics_algorithm/` 执行：

```bash
PYTHONPATH=src python examples/obb_routing_demo.py
python -m pytest tests/test_obb_routing.py -q
```

示例应输出 `Synthetic routing OK: (1, 11, 8)`，测试应全部通过。
示例不运行检测器，不报告准确率。

### 4.5 验证 NumPy 与 ONNX 路由计算一致性

对照脚本从调用者提供的本地 ONNX 反向追溯输出，保留以
`m0__output0`、`m1__output0`、`m2__output0` 为输入的 37 个路由节点，
然后使用 ONNX ReferenceEvaluator 和 NumPy 实现分别计算相同的合成预测。
脚本不会运行三个检测器，也不把模型图或权重保存进仓库。

```bash
# 仅用于结构对照的可选工具；不是库的运行依赖
python -m pip install onnx==1.24.0
PYTHONPATH=src python examples/verify_obb_routing.py your_model.onnx --report report.json
```

可选追加 `--single-model your_single_model.onnx`，同时比较各分支与单模型的初始化张量。
报告会记录这一比较的 SHA-256 和匹配数量。

脚本使用本例的分支名称和张量布局，不是任意 ONNX 的通用分析器。
成功时输出 JSON 报告且每组 `passed` 为 true；结果不一致会触发断言。
[验证报告](../../../../packages/robotics_algorithm/src/robotics_algorithm/vision/obb-routing-verification.json)包含三个随机种子下的 `[1, 11, 8400]` 输入、
全零并列输入，以及覆盖六类路由、右焊盘条件、分支分歧和多 batch 的构造输入。
5 组测试中的最大绝对误差均为 0。这一结果验证路由计算的一致性，
检测精度和运行开销仍需通过真实数据实验评估。

### 4.6 适用条件与技术局限

该方案直接使用相同候选索引，要求三个分支的特征层排列、候选顺序、图像预处理、
类别顺序、坐标尺度和角度表示兼容。**相同索引不保证预测的是同一物体**；
任意模型、不同分辨率或不同候选排列之间不能直接套用。

路由比较未经跨模型校准的置信度，偏自信的分支可能频繁赢得初选。
加权角度采用线性平均，接近周期边界或宽高交换的等价旋转框表示时，可能得到错误方向；
当前实现对角度也做线性平均。进一步改进时，可以单独测试角度对齐，
或保留所选分支的完整几何，并通过对照实验比较效果。

## 5. ONNX 部署一致性

部署示例采用 RGB、float32、NCHW、固定输入
`1 × 3 × 640 × 640`、opset 17，验证时 `rect=False`、FP32。
下面以自行训练得到的权重为例：

```bash
yolo obb val model=runs/obb/baseline/weights/best.pt data=data.yaml imgsz=640 rect=False device=cpu
yolo export model=runs/obb/baseline/weights/best.pt format=onnx imgsz=640 batch=1 dynamic=False half=False opset=17 nms=False
yolo obb val model=runs/obb/baseline/weights/best.onnx data=data.yaml imgsz=640 rect=False device=cpu
```

成功标志是生成 `best.onnx`，并在同一数据、输入尺寸和评估配置下得到两组可比较的指标。
运行这些命令需要准备相应的数据配置与训练权重。

直接使用 ONNX Runtime 时，还需要实现与导出模型匹配的 letterbox、BGR→RGB、
除以 255、HWC→NCHW、OBB 输出解码、旋转 NMS 和坐标还原。
不要预设所有 OBB 导出都具有同一输出形状或角度约定，应检查实际模型接口。
先用数张固定图比较预处理张量、原始输出和最终旋转框，再比较完整验证集指标；
只有总体 mAP 四舍五入后相同，不足以证明逐样本输出一致。

## 6. 与机器人视觉模块衔接

这份笔记补充检测前端的方法，不向库引入训练框架依赖。
OBB 检测提供的是二维几何；若用于机器人定位或抓取，还需要相机标定、深度和坐标变换。
可将检测中心或经过遮挡/无效深度检查的目标区域，与现有
[`pinhole.py`](../../../../packages/robotics_algorithm/src/robotics_algorithm/vision/pinhole.py)、[`depth.py`](../../../../packages/robotics_algorithm/src/robotics_algorithm/vision/depth.py) 和 [`planes.py`](../../../../packages/robotics_algorithm/src/robotics_algorithm/vision/planes.py) 配合使用。
二维长轴角度不能直接作为机械臂末端姿态，仍需确认相机外参、物体平面及抓取约束。

## 7. 用消融实验评估实际收益

路由计算的一致性、检测精度和运行开销是三个不同问题。评估组合策略时，
先固定验证集、标注、输入尺寸和后处理参数，再逐步增加路由与融合模块。

| 对照方案 | 要回答的问题 | 重点记录 |
| --- | --- | --- |
| P0、P1、P2 分别单独运行 | 各分支是否存在类别互补？ | 总体 mAP、逐类 AP、时延 |
| 仅最高置信度初选 S | 候选级选优是否优于单模型？ | 误检、漏检、置信度分布 |
| S + 类别路由，关闭加权 | 固定路由表是否带来收益？ | 各类 AP 的变化及整体变化 |
| 完整路由 + 右焊盘条件加权 | 条件加权是否改善目标类别？ | 右焊盘 AP、定位误差、其他类别变化 |

时延应在同一设备上预热后统计，明确是否包含图像预处理、模型计算和后处理，
并同时报告模型大小与峰值内存。三分支组合需要与单模型比较精度和成本，
根据部署预算决定是否采用。

训练与部署可以沿用“数据审查 → 固定基线 → 逐类分析 → 单项对照 → 部署复验”的流程。
其中，候选路由模块可以独立复用；类别映射、融合权重与增强策略则应结合具体任务验证。

NumPy 参考实现只依赖标准库与 NumPy，ONNX 为可选的本地验证工具。
Ultralytics、训练数据及模型权重按各自许可使用，不随本文分发。

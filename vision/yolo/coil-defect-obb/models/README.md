# 模型权重登记

权重本体不入 Git。每个发布版本在 `models/<version>/` 下留一份可审查的文本记录：

```
models/<version>/
├── README.md          # 模型卡：任务、基座模型与许可、数据版本、输入输出、指标、局限
├── manifest.yaml      # 权重文件名、下载 URL、sha256、大小、训练 commit 与配置快照
├── metrics.json       # 小型可复现指标（mAP、逐类指标等）
└── download.sh        # 下载并校验 sha256，默认写入被 gitignore 的本地缓存目录
```

目前尚未发布权重，因此还没有版本目录。新增版本要求：

1. 权重文件上传到 GitHub Release 或对象存储，**不要提交进仓库**
2. 模型卡必须写明基座模型、数据来源与许可、训练命令摘要与已知局限
3. `manifest.yaml` 记录 `sha256`，部署端加载前必须校验
4. 文件名与扩展名遵循仓库 `.gitignore` 约定（`*.pt` / `*.onnx` / `*.engine` 等均被忽略）

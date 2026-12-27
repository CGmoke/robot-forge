# 模型权重登记

权重本体不入 Git。每发布一版，在 `models/<version>/` 下建立：

```
models/<version>/
├── README.md          # 模型卡：任务、基座与许可、数据版本、输入输出、指标、局限
├── manifest.yaml      # 权重文件名、URL、sha256、大小、训练 commit 与配置快照
├── metrics.json       # 小型可复现指标
└── download.sh        # 下载到被 gitignore 的本地缓存并校验 sha256
```

目前尚未发布权重。发布前请确认数据、基座模型与权重的再分发许可。

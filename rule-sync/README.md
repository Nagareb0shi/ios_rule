# Shadowrocket 自动发布

`main` 管理脚本和 `rule-sync/sources.json`。每周一北京时间 09:17 运行；也可在 Actions 中手动运行 **Publish Shadowrocket rules**。验证后只提交到 `release`，不会推送到 `main`，不会强推。相同规则不产生提交。更改清单时修改同一个 JSON；删除一项会停止维护，不会自动删除已发布的文件。

发布内容：`Google_ALL.list`（Google + YouTube，先 Google 后 YouTube，保留各来源顺序并精确去重）、`XiaoHongShu.list`、`WeChat.list`、`MeiTuan.list`、`Netflix.list`、`TikTok.list` 和 `CHANGELOG.md`。每份列表保留来源。下载错误、不符合格式、或比上一有效基线缩减至少一半时，保留原发布。正文重新分发已由仓库所有者确认。

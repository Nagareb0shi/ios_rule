# Shadowrocket 规则日志试跑

此试跑仅读取本地文件并在屏幕显示差异，不联网、不改写规则、不自动提交或发布。示例使用虚构的 `.example` 域名；没有收录第三方规则，也没有安装 GitHub Actions 工作流。

## 手动试跑（Python 3，无需安装依赖）

从仓库根目录执行：

```sh
python3 rule-preview/preview.py
python3 -m unittest discover -s rule-preview -v
```

Windows 可将 `python3` 替换为 `py -3`。默认结果为新增 1 条、删除 1 条，并显示逐行差异。

也可比较两份本地规则（不会修改源文件）：

```sh
python3 rule-preview/preview.py previous.list candidate.list
```

改注释、空行或重复同一条规则不算有效变更。保留首次出现的规则顺序，并区分新增、删除和已有规则的相对顺序变化。空列表或明显不是规则文本的输入不会生成报告。这是结构检查，不是完整的 Shadowrocket 语法验证。

下一步：确认每个来源的稳定下载地址、访问和再发布许可，再决定是否启用每周同步。本 PR 不改现有规则。

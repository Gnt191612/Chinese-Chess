# 近期棋谱批次v3

2026-12-02从维护者已登录的[东萍](https://www.dpxq.com/)搜索结果前两页、官方导出文本区整理40盘，日期为2023-08-02至2024-04-06。不是完整生涯合集，也不保证全网最新。没有使用浏览器下载按钮、复制评注、图片或网页代码；不公开登录账号和原始页面。

40盘全部通过原生棋规逐着合法性验证，与旧40盘完整着法序列去重后共80盘；日期、赛事和双方身份来自导出字段，尚未与所有赛事公告独立核对。合法性验证不能证明比赛真实性。

维护者说明网站允许用于棋风训练；这不是站方书面开放许可，也不代表棋手本人授权或背书。新增事实着法和必要元数据保留第三方来源标记，不改标MIT或CC BY；旧CCPD部分继续遵循目录中CC BY 4.0及署名要求。再分发或商用者应自行核对适用条款。

三年半衰期以最新对局日期2024-04-06为基准；表演、盲棋及约战乘0.25，其他快棋/超快棋乘0.6，其他乘1。每盘训练权重再按本人/对手着法数归一，避免长局天然占优。

manifest.json保留每盘来源编号、原始赛事分类、规范文件SHA256、权重和排除记录。`training_not_yet_run`只描述导入时状态；后续实际训练见[policy-v3](../policy-v3/README.md)，不修改已固定的数据清单。原始可见导出JSON不入Git，其SHA256为`1f05bbc1c5d35f701198afe956fe3cabb7b7231b55e7203cf7cbc850a0dae5b9`。

新PGN的`normalized_sha256`按UTF-8、LF规范文本计算；Windows工作副本可为CRLF，核对时先归一换行。旧CCPD原始字节校验仍按原清单。

复现导入需要维护者自行取得的相同格式导出文本JSON：

```powershell
python tools/training/import_dpxq_batch.py --input <导出JSON路径> --old-data research/wang-tianyi/ccpd-expanded-v2 --probe build/training-probe/PositionProbe.exe --output <不存在的新批次目录>
```

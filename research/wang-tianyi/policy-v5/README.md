# 王天一历史棋风插件 v5

真实搜索抽查：按预定规则重放100盘各两个真实前缀，200/200合法、最大9015毫秒；159/200改变候选概率，实战着148/200进入最终候选，94/200被实际选中。与不加棋风权重但使用相同搜索候选相比，实战着的平均抽中概率增加15.25个百分点。这不是200盘完整对弈或人类盲评。配套EXE的图形界面也实测红方架中炮、黑方跳马并交还回合。未单独在全新Windows机器上安装验收。

本插件模拟真实比赛中**执黑时的布局和选招偏好**，不是王天一本人水平或本人授权产品。玩家执红；黑方仍按原引擎限时搜索，不把历史着法直接当最佳着。只有在原搜索允许的候选之间才改变概率。未见过的局面仍使用训练所得的棋子活动与格点偏好。

**使用**：配套安装版自带插件。自行编译请把本目录 `models/target.xqpolicy` 复制为新版游戏 EXE 旁的 `style.xqpolicy`，重启生效。移走文件并重启恢复默认模式。旧玩家 EXE 不支持新格式。通用与对手模型仅供实验对照。

**数据与效果**：历史合集核对1227条身份候选，1150盘通过，77条排除。测试前固定2019–2020两个整年，排除与训练同赛事、重复序列，并移除了与测试盘前41步完全相同的训练侧截断局。最终拟合1027盘，仍包含旧数据中截至2024-04-06的近期比赛。每盘按三年半衰期衰减；2024年4月的样本是表演局且另降权，不表示2024年常规赛效果已独立验证。模型约1.46 MiB，含14242条局面应手记录。验收后未用测试盘重拟合。

195盘封存比赛中100盘王天一执黑、95盘对手执黑。本人4985个黑方回合中81步只有一个合法选择；评价其余4904步，不删失利盘。下表按步计命中，损失比较另按整盘等权。

| 方法 | 首选命中/4904 | 前三命中/4904 |
| --- | ---: | ---: |
| 本人 | 1637 | 2732 |
| 通用（同结构、同样有布局谱） | 1634 | 2740 |
| 对手偏移 | 1603 | 2720 |
| 原v3部署模型 | 872 | 1718 |

整盘配对负对数似然：本人相对通用降低0.00714，按整盘重采样95%区间[0.00340, 0.01077]。在非本人执黑的95盘反而增加0.00619。改善主要在开局：前24个半回合内，本人着法平均损失从1.890降到1.873；后段仅从2.564降到2.563。不能把相对v3的通用建模进步都算成棋风改善，不能据此宣称玩家盲评可辨认或实战棋力提升。

**来源与权利**：原73盘来自既有CCPD与东萍批次，保留原署名和许可。新增历史事实样本来自[东萍历史PGN整理版](https://github.com/jxsword/qp-corpus/tree/2d9e6d3b8a1f2537c682ca4ccb2e54268f28219b/CGLemon-PGN/dpxq/ICCS)，整理来源见[CGLemon](https://github.com/CGLemon/chinese-chess-PGN)。按维护者说明用于棋风训练，不公开整份第三方档案、账号、页面或评注，不把数据和派生参数改标MIT，不承诺商业使用。日期、身份依据来源字段；合法性和去重并非赛事真实性背书。

**复现**：Windows、VS2022/EasyX、Python、NumPy和SciPy。先构建原生工具并下载固定版本数据（100924287字节，SHA256 `ed26ec20e1cea62286859fccd0da96e3aea31061bd4cd6b0d4d3edd561478fd3`）。脚本按比赛流式解析、核对Git对象哈希，按盘缓存特征。下列训练/评估命令拒绝覆盖结果；从单独的实验副本运行，将其已有的models、external.json和search.json留在原仓库备查，不修改它们。

```powershell
tools/training/build_probe.bat
python tools/training/import_style_corpus.py <固定档案路径> build/style-v5-cache/corpus.json
python tools/training/train_style_v5.py
python tools/training/train_style_v5.py --evaluate
tools/training/build_probe.bat style-v5
Copy-Item research/wang-tianyi/policy-v5/models/target.xqpolicy build/style-v5-live/style.xqpolicy
python tools/training/audit_style_search.py --v5 --exe build/style-v5-live/PositionProbe.exe --out research/wang-tianyi/policy-v5/search.json
```

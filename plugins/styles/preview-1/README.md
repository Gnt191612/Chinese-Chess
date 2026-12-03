# 三位棋手的历史棋风试玩

这三个插件是根据历史比赛拟合的非官方实验，不代表棋手本人参与、授权或当前水平。玩家执红、电脑执黑；仍由原引擎筛选合法候选，棋风参数只改变候选之间的相对权重。以下均是第五轮冻结的参数，不是三个名称配上一套默认模型。

| 棋手 | 这次可以体验什么 | 陌生对手开发观察（不是正式验收） |
|---|---|---|
| 王天一 | 保留历史 v5 布局表，在 24 盘原训练实战和 9 盘新增象甲实战上更新四项选招倾向 | 出谱后执黑 311 次选择未见稳定提升，执红回顾有退步；本包不取代原 v5。 |
| 许银川 | 307 盘早年正式比赛，含 1995 年两盘执红、一盘执黑的补谱 | 执红 112 次选择有正向信号；执黑 331 次未验证出稳定优势。玩家实际遇到的是执黑模型。 |
| 郑惟桐 | 161 盘实战；在不计重复棋谱的前提下，增选 322 个出谱后训练局面 | 执黑 315 次、执红 307 次的行为误差均略低于通用对照，但按对手重采样的区间仍跨零。 |

同档定义为皮卡鱼深度 10 的前五着中距首选不超过 25 分。观测的是吃子、出动、推进和落入对方半场的取舍，并非胜率或逐步复刻本人。王版仅评价开局前 24 个半回合之后，许、郑沿用既定全阶段开发棋，不能用三行比较棋手强弱。独立验收棋谱未启封。

## 下载与切换

[GitHub 试玩发布页](https://github.com/Gnt191612/Chinese-Chess/releases/tag/v0.6.0-preview.1)有三款 Windows x64 安装包。同一台电脑可以都装；从开始菜单打开对应的“棋风试玩”即可。默认各有自己的目录、棋局和卸载项，请不要手动选到同一个目录。可随时回到原来的标准版或历史 v5，不需要复制或删除存档。

自行编译时，把所选子目录里的 `style.xqpolicy` 放在**单独一份**游戏 EXE 旁，重新启动；不要同时放三个同名文件。复建安装包：用 VS2022 与 EasyX 构建 Release x64 后，从仓库根目录运行 Inno Setup 编译器：

```powershell
foreach ($who in 'wang','xu','zheng') {
    & 'D:\Software\Inno Setup 7\ISCC.exe' "/DPlayer=$who" "/DGameExe=$((Resolve-Path 'x64/Release/中国象棋.exe').Path)" 'tools/installer/ChineseChessPlayerPreview.iss'
    if ($LASTEXITCODE -ne 0) { throw '安装包编译失败' }
}
```

## 模型校验与来源

| 插件目录 | style.xqpolicy 的 SHA-256 |
|---|---|
| wang | `10edfe5ab2db0e0e25e2f89afc2e738f8ecd60cf385741768362533873ac86fe` |
| xu | `9488a4e53a78b5491d935af47900c5b21327d63472a1779defd78b3b534641e8` |
| zheng | `d42cf14932a3afe5d1ff4b61391025709ff81a1f5743c5b5404ca37d914373f3` |

资料来源包括[历史 v5 及其署名](https://github.com/Gnt191612/Chinese-Chess/tree/main/research/wang-tianyi/policy-v5)、[东萍历史 PGN 整理档](https://github.com/jxsword/qp-corpus/tree/2d9e6d3b8a1f2537c682ca4ccb2e54268f28219b/CGLemon-PGN/dpxq/ICCS)、[广象网](https://www.01xq.com/)、[固定版本的社区赛事档案](https://github.com/chasoft/community-xiangqi-games-database/tree/31c663f575c357bf96e878e2b8af0cd7b83f4906)及已记录的赛事棋谱。CCPD 署名 Yu-Han Tseng（CC BY 4.0），原说明和许可随包提供。模型是本项目拟合的轻量数值，不是原始棋谱或棋手评注。

离线教师为 Pikafish-2026-09-06 Windows 通用构建，程序 SHA-256 为 `0d57d64c212e78f96cba9e5e4f140d8872f8faa42ea631a27ab6c5db08509da3`，匹配的 `pikafish.nnue` 为 `7d13d73569a9b571ba0eb20cf1596247bc2a42738967e61afef6482b231e900e`。玩家包不含教师、NNUE、原始棋谱、标注、个人经验或个人棋局。源码的 MIT 声明不覆盖第三方资料及本批棋风参数；本次仅提供非商业研究试玩，不声明参数可商用。

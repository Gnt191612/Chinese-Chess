# 王天一历史棋谱与棋风原型

最新实验为[48维上下文棋风插件v2](policy-v2/README.md)：补出6盘遗漏原谱，新增攻击、保护、悬子及将帅压力等特征，保留完整内部验证与局限。近期棋谱尚未取得，不宣称复现近期棋风。

后续实现了不依赖相同局面命中的[28维着法先验插件](policy-v1/README.md)，含真实训练参数和完整负面评价；功能可启用，但个性化效果尚未达标。下文查表原型保留作对照，不以新模型掩盖旧结果。

这是研究原型，不是已完成的“最新王天一棋风模型”，不代表本人参与、授权或背书。

## 数据

来源：Yu-Han Tseng and Bo-Nian Chen (2026)，[Chinese Chess Practical Dataset (CCPD)](https://github.com/Yvonne761/Chinese-Chess-Practical-Dataset)，固定提交`368a47a947773dd8692c026e286dd19b6277b993`，上游声明CC BY 4.0。目录内保留原LICENSE、README、原始PGN与来源路径/SHA清单；原PGN字节未改动，另生成解析、去重和偏好数据，派生数据同样按CC BY 4.0标注，而非MIT。上游许可声明不等于独立验证每盘真实性。

按Red/Black（或White）字段精确匹配王天一，共43份原始文件；34盘经本项目棋规逐着验证且日期可解析、序列不重复，5份重复、4份日期无法可靠解析被排除。日期来自原PGN头部，仅做格式校验，未与赛事公告独立核对；源数据疑点应先审核再进入正式训练。

最新可解析日期2013-04-17，远不足以代表近期棋风。日期缺失不从赛事名称猜测。当前没有同期其他棋手的时代基线；不得把“年代特征”宣称成个人风格。

## 原型机制与启用

最新20%整盘按时间留作测试，未参与偏好计数。训练盘仅学习王天一本人一方，按数据截止日期计算三年半衰期权重，不能用软件当天冒充新棋谱。生成1143条“精确局面+本人着法”偏好，红黑分开、不镜像转换。当前游戏AI只执黑，因此红方偏好不会在黑方回合命中。

将`ccpd-368a47a/style.xqstyle`复制到**重新编译的新版**游戏EXE旁，重启即可启用；移走该文件并重启即可停用，不会覆盖个人经验。旧玩家Release不支持此格式。本轮不发布新的玩家安装包。

运行时仅在原AI完整搜索得到的近似评分合法候选之间增加抽样偏好；不改变棋规、搜索评分或剪枝，不直接照搬历史劣着。出谱不命中即回退原AI。快速开局库路径目前仍用原开局逻辑，插件不覆盖；插件不是覆盖所有中局的神经网络，也未接入皮卡鱼进行正式棋力训练。

文件限制16MiB、最多10万条；格式不合法整库回退，不执行DLL或脚本。需重启加载，不在线自动下载。

## 复现

```powershell
tools/training/build_probe.bat
python tools/training/build_player_style.py --archive training/engines/pikafish-2026-09-06/CCPD-source.zip --probe build/training-probe/PositionProbe.exe --output research/my-new-batch
python tests/test_player_style.py
python tools/training/evaluate_player_style.py --data research/wang-tianyi/ccpd-368a47a --probe build/training-probe/PositionProbe.exe
```

当前只交付来源可追溯的研究棋谱和可运行偏好原型。首次时间留出评价：7盘测试、386步本人着法，精确局面命中11步（2.85%），全分母Top-1命中6步（1.55%）；未命中不算正确。这说明仅靠旧棋谱同局面查表覆盖率很低，不能满足泛化棋风要求，也不等于游戏的走棋准确率。未据测试结果调参，半衰期仍保留预先设定的三年。

尚未验证对同期基线的个性化增益、实战棋力与启用后的10秒性能。真正的近期版本仍需要许可清楚且日期核实的近年比赛，以及可泛化的人类着法先验，独立评价通过后才可称为棋风版本完成。不得用这34盘旧棋谱宣传为当前本人水平。

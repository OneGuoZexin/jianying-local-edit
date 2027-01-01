# 维护优先级 · Maintenance priorities

当前目标是让新用户在空目录里完成一次可撤销的试改，同时保护已经剪好的内容。以下优先级按影响和证据排列。

## 反馈来源与历史问题

2027 年 1 月 1 日核对公开页面时，[开放问题](https://github.com/OneGuoZexin/jianying-local-edit/issues)和[开放拉取请求](https://github.com/OneGuoZexin/jianying-local-edit/pulls)均为 0。[已关闭的 Issue 搜索页](https://github.com/OneGuoZexin/jianying-local-edit/issues?q=is%3Aissue+state%3Aclosed)也未显示匹配条目。下表来自旧版记录、代码和合成用例，不能据此推算故障发生率。

| 证据 | 影响 | 本地处理及保留边界 |
| --- | --- | --- |
| 旧版安装对照中，不同来源的同名包对 `rise_ms` 支持不同。旧版 6 项测试中 4 项因该参数不识别失败。参见 [v0.2.0](https://github.com/OneGuoZexin/jianying-local-edit/commit/4d2539ad47fb6fe436061a5337e4d08c4dcc492b) 和[预设测试](../tests/test_smoke.py)。 | 执行到半途才发现版本不一致。 | 预检显示版本并检查必需文件。安装拒绝覆盖。旧包不会自动更新。 |
| [v0.3.0](https://github.com/OneGuoZexin/jianying-local-edit/commit/b42c68a159a81aa0878922092b454761427f732b) 前，部分新建普通字幕带三组空逐字数组和空动画引用。[字幕回归测试](../tests/test_mate_captions.py) | 能生成工程，却无法继续改字或插入。 | 只接纳已知空结构。真实逐字时间、多样式、未知或共享动画仍需保护。 |
| [v0.3.1](https://github.com/OneGuoZexin/jianying-local-edit/commit/eeb290df5a9543a3269f3dbfbd439f9ebf14ea66) 前，本地 WAV 的 `extract_music` 类型未被识别。[媒体回归测试](../tests/test_mate_portable.py) | 合法拟音替换被拒绝。 | 识别该 WAV 类型，仍需验证采样率、声道和使用时长。其他类型需独立证据。 |
| 旧版[编辑逻辑](https://github.com/OneGuoZexin/jianying-local-edit/blob/v0.3.1/skills/jianying-local-edit/scripts/edits.py)直接写目标增益，文件名和时间范围可能完全不变。 | 看名称和时间无法发现音量设错。 | 核对预览中的增益前后值。当前为 0.6 时，减半应填 0.3。 |
| [缓存预设用例](../tests/test_smoke.py)用模拟文件，[矩形用例](../tests/test_mate_portable.py)用模拟资源。 | 文件校验通过时，客户端仍可能缺素材或显示不同。 | 文档单列资源要求和实机验证范围。旧文档提及的 Windows 剪映 12.1 入场效果不能推及其他版本或功能。 |

## 下一步与验收标准

**P0 · 保护手改和恢复能力。** 任何会写错草稿、覆盖后续编辑、丢失备份或泄露个人数据的可复现问题都应阻止分发。

[恢复测试](../tests/test_recovery.py)在本地 Windows 的临时明文副本上通过 8 项。前六项分别验证错误预览值、任务与草稿错配、暂存被改、备份被改、写入后已有手改和文件占用时拒绝覆盖。另两项验证仅镜像已写入时可恢复，以及在第二次写文件前注入可捕获中断时，首个文件会自动回退、日志会标明回退结果。测试逐字节比较主文件和镜像。

从仓库根目录可单独复测。

```powershell
py -3.11 -B -X utf8 -m unittest discover -s tests -p test_recovery.py -v
```

在 [12.2 客户端测试](compatibility.md)中，案例 20 已通过打开、原速播放和本地导出。启动阶段还观察到其他新草稿的登记元数据被更新。需要原库完全不变时，只在独立空库测试。若草稿 ID 或文件状态有变化，重新检查并另建任务，不用旧任务强制恢复。

仍需在隔离环境验证进程被终止、磁盘耗尽、实际客户端竞争写入和回退再次失败的情况。不能把模拟文件占用或捕获异常的结果外推到真实停电。

**P1 · 首次安装和实际播放。** 首先用解压后的包在第二台 Windows x64 电脑复现核心演示，分别记录有无 ffprobe 和可选扩展的结果。先复现 12.2 的案例 20，再逐一验证 01 和 10、保存后重新打开、不同客户端版本及更多效果。记录完整版本、是否打开、原速播放结果与导出结果。每项可标未测。客户端测试与脚本测试分栏，不能用一种替代另一种。

**P2 · 扩展编辑范围。** 优先收集真实需求对应的合成最小样例，例如多样式字幕、共享源文件、复杂关键帧和其他帧率。每增加一种可编辑结构，配一个可恢复的成功案例和一个仍须拒绝的相邻案例。资源相关问题先区分索引、缓存与实际播放，再考虑扩大支持范围。

## How to triage a report

- **P0** blocks distribution when a reproducible issue risks overwriting edits, losing a backup or exposing private data. Eight synthetic Windows tests passed, including a catchable interruption between file writes. Power loss, process termination and real client contention remain untested.
- **P1** covers clean installation on a second machine and version-specific client checks. Record opening, normal-speed playback and export separately.
- **P2** covers new structures and effects. Require a minimal synthetic sample, a reversible positive test and a nearby rejection case.

The public open-issue and open-PR counts were both zero at the time of review. The public closed-issue search returned no matches. These priorities reflect historical fixes, test coverage and remaining risks.

# 兼容性实测 · Compatibility matrix

**2027-01-01 · 0.4.0 · 单台 Windows 10 x64，build 19045。** 全新目录、清空 PATH 或隔离 Python 的结果只代表相应测试环境。已在同机剪映专业版 12.2.0.15103 实测案例 20，尚未换机复验。

## 已运行的脚本与媒体检查

| 环境 | 实际执行 | 结果 |
| --- | --- | --- |
| CPython 3.11.2 x64，PowerShell 5.1.19041.5965 和 7.6.9 | 直接运行首页命令，中文及空格目录，预检、试装、01 自动撤销、10 分步试改 | 两个 Shell 均通过。音量为 0.8 → 0.4，回滚后与备份逐字节一致 |
| 3.11.2，未提供 ffprobe 或第三方 Python 包 | 独立安装，UTF-8 JSON，使用随包模板 | 01–12、19 可用。13–18、20 提前提示缺 ffprobe |
| 3.11.2，ffprobe 8.1.1 | 20 个案例的预览、应用、文件回读和恢复 | 20/20，含 WAV 与 MP4 替换。逐条比对具体期望，见[案例测试](../tests/test_demo.py) |
| 3.11.2，可选扩展 c2557ca、pymediainfo 7.0.1、FFmpeg 8.1.1 | [新建与检索测试](../tests/test_mate_portable.py)，生成明文三轨工程 | 使用已校验的本地扩展。验证数据结构、索引与模拟蒙版，未复测首次联网安装 |
| 合成 JSON 与模拟镜像 | [恢复测试](../tests/test_recovery.py)，错误任务、备份与暂存变动、文件占用、后续手改、模拟中断 | 8 项通过。写入中途注入异常，已写文件自动回退。未模拟断电或真实客户端进程 |
| FFmpeg 8.1.1 | 四个原创素材解码、抽帧、音效起点，案例 20 对照样片 | 6 秒 × 两对，30 fps，48 kHz。对照样片 12 秒，360 帧。仅为媒体检查 |
| CPython 3.10.11 x64 | 使用 `-S` 执行预检 | 按预期拒绝，退出码 1。不要用系统默认的其他 Python 版本 |

## 客户端版本与证据边界

| 产品或版本 | 现有证据 | 本版本打开 / 原速播放 / 导出 |
| --- | --- | --- |
| **剪映专业版 Windows 12.2.0.15103** | **案例 20**「潮汐」独立测试副本，6 秒视频、独立拟音、3 段普通字幕。详见下方记录 | **通过 / 通过 / 通过** |
| 剪映专业版 Windows 12.1.0.15034 | [旧版运行记录](../skills/jianying-local-edit/references/runtime.md)提及此版本保存的草稿副本曾做文件读写与回退。旧版 12.1 还记录过单样式字幕入场。此轮预设测试用模拟文件 | 未测 / 未测 / 未测 |
| 剪映 Windows 11.5.0.14471 | 历史运行组件的版本标识，不能据此判断客户端兼容性 | 未测 / 未测 / 未测 |
| 模板字段 5.9.0 | 来自生成库的格式元数据，无对应实机测试 | 未测 / 未测 / 未测 |
| 其他剪映 Windows 版本 | 尚无本版本的客户端验证记录 | 未测 / 未测 / 未测 |
| CapCut、macOS、移动端 | 不在本次 Windows 支持范围 | 未测 / 未测 / 未测 |

Windows 11、ARM64、32 位 Python、Python 3.12 及之后版本、弱网下载和跨机迁移未测。目标环境限定 Windows x64 和 CPython 3.11 x64。使用真实工程前请在剪映内复制并关闭副本。保留媒体，先检查再试改。

## 12.2 实际打开、播放与导出

1. **打开**　从独立 ZIP 试装的 Skill 运行 `demo.py preview 20`，核对计划后 `apply`。用已应用的两个 JSON 文件另建唯一命名的客户端副本，分配新工程 ID，更新副本目录、名称和创建、修改时间，保留媒体的绝对路径。剪映首页识别出 6 秒草稿。编辑器显示水面画面、独立音轨波形和 3 段字幕，无缺失提示。此步骤需要单独制作客户端副本，`demo.py run` 会自动撤销。
2. **播放**　剪映内从零点原速播放至 6 秒，核对末帧「水面又静了」。从头重播，系统输出中听到三次水滴声。未改变系统音量。
3. **导出**　沿用客户端 2K、30 fps、MP4 设置，云端自动备份关闭。客户端显示导出成功。实际视频为 H.264、2560 × 1440、180 帧，源画面为 1280 × 720。AAC 为 44.1 kHz 双声道。视频流 6.000 秒，音轨约 6.014 秒，超出的约 14 毫秒为静音。
4. **复核**　成片音画完整解码。与无字幕源逐帧比较并检查实际画面，「第一滴」在 0.4–1.7 秒，「涟漪散开」在 2.6–4.0 秒，「水面又静了」在 5.2–6.0 秒。拟音与原始 WAV 对齐后，落点为 1、3、5 秒。两声道合计能量对应的线性增益约 0.643–0.649，工程设定为 0.65。

**草稿库注意事项**　测试中观察到，客户端启动并扫描草稿库时，未手动打开的其他新草稿也可能被登记，`draft_meta_info.json` 中的工程 ID、封面和管理字段可能变化。主时间线和镜像的哈希保持不变。客户端退出编辑器后，测试副本的元数据也已不能直接用普通 JSON 解析。本次没有验证该副本在客户端保存后的再次编辑或恢复。请保留原工作区，避免复用先前的审阅值。需要原库逐字节不变时，请在空白的独立测试环境验证，或只运行离线练习。

本次只覆盖案例 20 的普通三轨工程。其余 19 例、真实工作项目、花字、蒙版、付费特效和无人值守批量导出没有在此版本实测。首页的 12 秒对照视频仍为 FFmpeg 合成演示。

## 怎样补一条客户端记录

记录具体剪映版本、系统 build、Skill 版本和合成案例编号。用独立测试副本，分别核对打开、字体和剪点、原速播放字幕及三次提示音、导出后解码。每栏填通过、失败或未测。客户端可能自动更新草稿，打开过的副本不应再强制使用旧任务回滚。使用[反馈模板](../.github/ISSUE_TEMPLATE/bug_report.yml)，省略用户路径、账号和草稿内容。

## English

Tests used one Windows 10 x64 machine, build 19045, with CPython 3.11.2. The quickstart ran in Windows PowerShell 5.1 and PowerShell 7.6.9. Thirteen exercises work without ffprobe. All twenty passed with ffprobe 8.1.1. Tests cover file content, guardrails and exact restoration. The optional builder was already installed. Python 3.10.11 was rejected by preflight.

**Jianying Pro 12.2.0.15103 on Windows passed opening, normal-speed playback and local export for case 20 only.** The applied draft was copied to a new folder with a fresh ID and updated paths and timestamps. The exported 2560 × 1440 MP4 decoded successfully with 180 frames at 30 fps, all three captions and sound cues at 1, 3 and 5 seconds. Client startup may update metadata for other drafts in the same library, including IDs and cover fields. Use an isolated test environment when the original library must stay byte-identical. Editing after client save, other cases, native effects and other client versions remain unverified. The older 12.1.0.15034 evidence concerns file round trips. 11.5.0.14471 identifies a component version and 5.9.0 is template metadata. Neither is a client test. Windows 11, other Python versions, CapCut, macOS and mobile clients have no positive evidence here. Record each client step independently when reporting results.

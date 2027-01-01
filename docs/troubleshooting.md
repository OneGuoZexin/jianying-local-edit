# 排错指南 · Troubleshooting

**写入中断或担心覆盖手改时，先停下。** 保留草稿副本、外部媒体和完整任务目录，直接看[写入与恢复](#recovery)。不要清理锁、覆盖备份或反复运行命令。

**If a write was interrupted, stop.** Keep the draft copy, external media and entire job folder. See [Recovery](#recovery). Work on a copy and keep the original untouched.

## 先把故障缩小到一步 · Isolate the failing step

在含 `SKILL.md` 的目录打开 PowerShell。依次运行，遇到失败就停在该步。以下三步只使用测试数据。每次运行演示都选全新的目录。

```powershell
py -3.11 -B -X utf8 .\scripts\doctor.py
py -3.11 -B -X utf8 .\scripts\check_install.py
$work = Join-Path $env:TEMP ("jy-demo-" + [guid]::NewGuid())
py -3.11 -B -X utf8 .\scripts\demo.py run 01 --work "$work"
```

| 失败位置 · Step | 先检查什么 · What to check |
| --- | --- |
| `py` 找不到，或 Python 版本不符 | 用 `py -0p` 查看解释器。选择 Windows x64、64 位 Python 3.11。没有启动器时用 3.11 的完整路径代替 `py -3.11`，PowerShell 在带引号的程序路径前加 `&`。 |
| 找不到 `doctor.py` 或 `demo.py` | 在当前目录运行 `Get-ChildItem .\scripts` 并核对 `SKILL.md` 版本。旧发布包没有这两个入口。解压完整的新包，按[安装说明](installation.md)选空位置试装，保留旧版。 |
| 安装提示目标已存在 | `--dest` 接受父目录。选另一个父目录，检查目标下只有一层 `jianying-local-edit\SKILL.md`。别把新版直接叠到旧版。 |
| 自检失败，或 `Access is denied` | 先确认临时目录可写且有空间。路径含空格时加引号。用本机普通文件夹重试，避开同步盘、链接和受保护目录。不要为此关闭安全软件。 |
| `Use a new --work directory` / `Keep --work on local disk outside the skill` | 为每次 `run` 或 `preview` 指定新的本地目录，放在技能和草稿库外。仅分步 `apply`、`restore` 沿用预览目录。 |
| `Missing ffprobe` | 用 `py -3.11 -B -X utf8 .\scripts\demo.py list` 查看依赖。先试无 `[ffprobe]` 标记的案例，例如 01。 |
| 演示结束后字幕仍是原文 | `run` 会自动还原。查看 `preview.txt` 和终端的 `byte_identical`。需要停在写入后检查时，按[分步演示](../skills/jianying-local-edit/demo/README.md)操作。 |
| `Wrong review` / `Demo job mismatch` | 确认 `--work` 和 `--review` 来自同一次预览。勿移动目录或编辑任务文件。目录内容已变更时保留现场，另选新目录练习。 |
| 案例 01 通过，只有特定草稿失败 | 暂停写入，核对草稿版本、素材位置和轨道类型。基础试验通过只证明文件流程可运行。 |

Run the three checks one at a time from the folder containing `SKILL.md`. Use 64-bit Python 3.11 on Windows x64. Older ZIPs lack the new scripts. Keep the previous installation and try a fresh parent directory. If case 01 passes, check the specific draft, media and edit type below.

## 只读检查与试改 · Inspect and stage

将 `$draft` 设为已保存、已关闭的草稿**副本**目录绝对路径。先看时间范围，示例为前 5 秒。

```powershell
py -3.11 -B -X utf8 .\scripts\jy.py inspect --draft "$draft" --start 0 --end 5
```

| 现象或错误片段 | 原因和处理 |
| --- | --- |
| 只看到轨道数量 | 未指定时间范围时默认显示概况。加 `--start` 或 `--end`，单位为秒。 |
| `Select one draft folder` / `Missing local project ID` | 选择含 `draft_content.json` 及完整项目元数据的文件夹。不要选草稿库上一级或单个文件。 |
| `Active timeline copies differ` / `Divergent companions` | 活动时间线或伴随文件存在不同版本。在剪映里先确认哪版正确，保存并退出，等同步结束后重新做副本。仍冲突就停止，不要手工抹平差异。 |
| `Use a new job path` / `Store jobs outside the draft` | 在草稿库和仓库之外选尚不存在的任务目录。每改一次计划都用新任务重新 `prepare`。 |
| `Unexpected old value` / `KeyError` | 从本次 `inspect` 找片段 ID，逐字核对 `old`。同一计划按顺序执行，若前一步改过文字或文件名，下一步匹配改后的值。 |
| `Multiple or nonstandard text runs` / `Timed words` / `Use a simple text template` | 优先选普通单样式字幕。v0.3.0 起识别特定空逐字数组和空动画。真实逐字时间、多样式、关键帧或未知引用需单独处理，勿删掉这些字段来通过校验。 |
| `Wrong FPS` / `Overlapping segments` / `Out of timeline` | 核实**工程**帧率。`frames` 的结束帧不包含在内。例如 30 fps 时 `[30,60]` 覆盖第 1 秒至第 2 秒前。同轨不可重叠，结束时间不能超出工程。 |
| 音量变化与预期不符 | `gain` 是目标线性增益。先读 `volume`，例如 0.6 减半填 0.3。存在关键帧时停止，改用剪映手动调整。 |
| `diff.unresolved_paths` 非空 | 先排查缺失素材，包括未改片段引用的文件。确认素材可访问后再审查新计划。备份草稿目录不会复制外部媒体。 |

Use a time range to see segment IDs. Match the current `old` value at each step. Check timeline fps and half-open frame ranges. Gain is absolute. If mirrors differ or paths are unresolved, stop and check the project in Jianying before starting a new job. See the [plan reference](../skills/jianying-local-edit/references/operations.md).

## 媒体与可选扩展 · Media and optional tools

- **找不到 ffprobe**。用 `Get-Command ffprobe` 与 `ffprobe -version` 检查当前终端。安装 FFmpeg 后重新打开 PowerShell。仅修改普通文字可跳过媒体替换。
- **`Audio format changed` / `Pixel format changed` / `Match dimensions`**。原片与新片各运行一次下方命令。核对容器、画面尺寸、像素格式、音频采样率与声道。新文件单独存放。剪映标为 `extract_music` 的本地 WAV 替换自 v0.3.1 起支持。
- **`Invalid source_us` / `Source and target differ`**。`source_us` 填源文件中的起点和使用时长，单位微秒。使用时长应匹配目标片段，误差约半帧以内。移动音视频用 `timing` 保持时长。
- **`Shared source path` / `Shared local ID` / `Duplicate material first`**。多个片段共用素材时先在剪映副本中独立化目标引用，重新检查。仅在磁盘上换个文件名不足以消除工程内的共享引用。
- **`Need a single cached native slide up text preset`**。先在独立测试工程里手动使用一次“向上滑动”。若资源缺失或有多个版本，去掉 `rise_ms` 重新试改。保留已有动画和缓存。
- **`mate.py doctor` 报缺组件、花字不可用或缺矩形模板**。只有新建和搜索等功能需要该扩展。确认需要后再按[扩展说明](../skills/jianying-local-edit/references/mate.md)安装和校验。资源索引无法保证客户端已下载或有权限。缺本机矩形模板时可先省略 `mask`。

将 `$media` 设为待查文件的绝对路径，每次检查一个文件。

```powershell
ffprobe -v error -show_entries stream=codec_type,width,height,pix_fmt,sample_rate,channels,duration -of json "$media"
```

Set `$media` to each local file in turn. Match container, dimensions, pixel format, sample rate, channel count and usable duration. Keep both files. Native effects depend on local resources. Skip unavailable effects when testing the basic edit.

<a id="recovery"></a>

## 写入与恢复 · Recovery

**打开客户端后出现任务或 ID 不匹配。** 剪映 12.2 在启动时可能登记同库的其他新草稿，改写元数据、工程 ID、封面字段等。保留原任务和当前草稿，先重新只读检查。如果格式或身份发生变化，停止使用旧预览和备份写回。需要原库完全不变时，请使用独立测试环境。Client startup may update draft registration metadata. Re-inspect and start a fresh job after any change. Never force an old review onto a newly registered project.

| 提示 | 安全处理 |
| --- | --- |
| `File busy or unavailable` / `Draft lock changed` | 保存并正常退出目标草稿，暂停同步。不要强行结束进程或删除锁。重新只读核对，有变化就新建任务。 |
| `Draft changed` / `Concurrent change` | 有别的写入。保留最新手改，从当前副本重新检查和备份，旧预览作废。 |
| `Wrong review token` / `Staged changes no longer match` / `Backup changed` | 确认同一个草稿、任务和预览输出的完整 `review` 值。备份、暂存或清单已变动时停止，勿编辑校验值。 |
| `New media moved or changed` | 新媒体在预览后改变。固定媒体路径和内容，重新备份并试改。 |
| `Unrelated changes detected` | 后续编辑或客户端生成的文件不在本次任务范围内。保留当前项目和任务副本，另行比较差异。禁止用旧备份覆盖。 |
| `Rollback incomplete`、断电或程序中断 | 冻结现场。保留当前草稿副本和整个任务目录，在本地检查 `transaction-*.jsonl`、`backup`、`staged`、`review.json`。无法确认状态时不要继续自动写入。 |

正常撤销仅限用户确认、任务文件完整且无后续手改的情况。用原任务的 `restore`，完成后重新 `inspect` 并在客户端打开副本核对。演示工具与真实草稿工具的命令参数不同，真实草稿流程见 [SKILL.md](../skills/jianying-local-edit/SKILL.md)。

Keep the entire job and current draft. Never force an overwrite, edit a review token, delete a lock or copy an old backup over later edits. Restore only with the original job and review value when no unrelated edits have occurred. Check the copy in the client after file verification.

## 如何反馈 · Report a problem

优先用案例编号、失败步骤、版本、退出码和一行脱敏错误[提交反馈](https://github.com/OneGuoZexin/jianying-local-edit/issues/new/choose)。不要上传真实草稿、账号、媒体、字幕、备份、任务文件或整段终端输出。可用 `<draft>`、`<job>`、`<media>` 代替路径。

Share a case number, failing step, versions, exit code and one redacted error line. Keep drafts, logs, local paths, accounts, IDs and review values private.

# 剪映本地草稿编辑 · Jianying Local Edit

[English](README.en.md) · [安装](docs/installation.md) · [20 个案例](skills/jianying-local-edit/references/examples.md) · [实测范围](docs/compatibility.md) · [排错](docs/troubleshooting.md) · [参与维护](CONTRIBUTING.md)

在 Windows 上告诉 Codex 要改哪几秒，先看差异，再把改动写进剪映草稿副本。你可以只修一句字幕，保留手动调好的剪点，也能换镜头、挪拟音、调音量。单独用 Python 也能跑完整练习。

> 把片尾的「下次在见」改成「下次再见」。不要动时间、位置和字号。先把前后对照给我看。

[![第 20 例同一时刻，左侧是行星和「进入轨道」，右侧是水滴和「第一滴」](docs/compare.jpg)](docs/case-20.mp4)

[看 12 秒前后对照](docs/case-20.mp4)　案例 20 用同一条时间线替换画面、拟音和字幕。这条对照视频由 FFmpeg 合成。另用剪映专业版 Windows 12.2.0.15103 实测案例 20，打开、原速播放和导出均通过。[查看 6 秒成片验收数据和限制](docs/compatibility.md)

[下载 v0.4.0 安装包](https://github.com/OneGuoZexin/jianying-local-edit/releases/download/v0.4.0/jianying-local-edit.zip) · [发布说明与 SHA-256 校验值](https://github.com/OneGuoZexin/jianying-local-edit/releases/tag/v0.4.0)

项目由社区独立维护，基础流程全程本地运行，无需剪映 MCP、积分或账号，不会启动剪映或自动导出。

## 第一次运行，只用随包素材

准备 Windows x64、[64 位 Python 3.11](https://www.python.org/downloads/windows/) 和 PowerShell。打开有 `SKILL.md` 和 `install.cmd` 的文件夹。源码包里是 [skills/jianying-local-edit](skills/jianying-local-edit/)，独立包里是 `jianying-local-edit`。**在这个文件夹里运行**下方命令。试装目录每次新建，不会注册为个人技能。

```powershell
$trial = Join-Path $env:TEMP ("jy-" + [guid]::NewGuid())
py -3.11 -B -X utf8 .\scripts\doctor.py
if ($LASTEXITCODE) { throw "Preflight failed" }
.\install.cmd --dest "$trial"
if ($LASTEXITCODE) { throw "Install failed" }
$sk = Join-Path $trial 'jianying-local-edit'
py -3.11 -B -X utf8 "$sk\scripts\demo.py" run 01 --work "$trial\01"
if ($LASTEXITCODE) { throw "Demo failed" }
Get-Content -Encoding UTF8 "$trial\01\preview.txt"
```

成功时会看到这一行差异，随后可在 `$trial\01` 中核对文件。

```text
subtitle        "下次在见"  4.200–5.800s → "下次再见"  4.200–5.800s
```

`preview_unchanged`、`applied`、`restored`、`byte_identical` 四项都应为 true。最后一项表示演示副本的文件集合与逐文件哈希已恢复。若中途报错，按[排错指南](docs/troubleshooting.md)处理。

## 想停在预览这一步

沿用上面的 `$sk` 和 `$trial`，这次把音效调到当前的一半。以下命令只生成预览和备份。

```powershell
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$work = Join-Path $trial '10'
$demo = Join-Path $sk 'scripts\demo.py'
$preview = py -3.11 -B -X utf8 $demo preview 10 --work "$work" | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or !$preview.review) { throw "Preview failed" }
Get-Content -Encoding UTF8 "$work\preview.txt"
```

核对 `pulse.wav  0.8 → 0.4`。确认要试写后运行下段，只改 `$work\copy`，在返回的音轨中查看 `volume`。

```powershell
py -3.11 -B -X utf8 $demo apply --work "$work" --review $preview.review
```

需要撤销时，若没有后续改动，用刚才的任务和审阅值恢复。

```powershell
py -3.11 -B -X utf8 $demo restore --work "$work" --review $preview.review
```

[分步说明和目录结构](skills/jianying-local-edit/demo/README.md)　·　[案例计划](skills/jianying-local-edit/demo/cases.json)　·　[自制音画素材与源码](docs/media.md)

## 选一个剪辑任务

| 想解决的问题 | 从哪个案例开始 | 额外依赖 |
| --- | --- | --- |
| 片尾错字、双语断行、漏掉一句、倒数、改完标题继续借用样式 | 01–05 | 无 |
| 字幕来不及看、提前退场、避开动作，或把一句拆成两条 | 06–08、12 | 无 |
| 拟音慢三帧、音量减半、静音展厅版、英文节拍提示 | 09–11、19 | 无 |
| 换画面或音色、剪出一滴水、把尾音提到开头 | 13–18 | [ffprobe](https://ffmpeg.org/download.html) |
| 把行星短片重剪成潮汐短片 | 20 | ffprobe |

[20 个案例](skills/jianying-local-edit/references/examples.md)每个都附命令、具体改动和验收点。只想看清单可运行 `py -3.11 -B -X utf8 "$sk\scripts\demo.py" list`。

## 正式使用

**留意草稿库扫描。** 剪映启动时可能更新其他新草稿的登记信息，包括草稿 ID。需要原库文件逐字节不变时，请在独立空库环境里做客户端测试。上面的离线练习不启动剪映。

1. 确认没有其他同名技能后，在原解压目录运行 `.\install.cmd --user`。目标是 `%USERPROFILE%\.agents\skills\jianying-local-edit`，碰到已有目标会停止。自定义技能目录请看[安装与升级](docs/installation.md)。
2. 在剪映中复制草稿，保存、关闭副本并等同步结束。保留原素材。明确指定含 `draft_content.json` 的副本目录，先让 Codex 只读检查。
3. 确认目标片段后，按 [Skill 流程](skills/jianying-local-edit/SKILL.md) 新建独立任务，先备份、试改并检查差异。确认后再写回。若发现后续手改、文件占用或镜像不一致，保留现场。不要用旧备份覆盖。
4. 在剪映打开副本，以原速播放改动前后几秒。备份不含外部媒体。命令输出、备份和任务目录可能包含素材路径与字幕，反馈时只需案例号和一行脱敏错误。

```text
请用 $jianying-local-edit 只读检查我指定的草稿副本。列出前 20 秒的字幕和音轨。
找到「下次在见」后先给我时间范围、原文和改法。不要写回。
```

基础案例使用明文 JSON。部分本地格式另需运行组件，复杂关键帧、逐字字幕、共享素材和已有动画有编辑限制。[操作参数](skills/jianying-local-edit/references/operations.md) · [组件与恢复](skills/jianying-local-edit/references/runtime.md) · [版本与未测项](docs/compatibility.md)

## 可选的新建和效果

[新建扩展](skills/jianying-local-edit/references/mate.md)可用自己的素材搭建分轨草稿，查询资源，制作关键词高亮和花字。首次安装需另行联网获取固定版本的 capcut-mate 与 pymediainfo。预设、动态矩形模板和效果权限取决于本机，基础练习无需安装这些组件。

## 维护与许可

[版本记录](CHANGELOG.md) · [已知问题和优先级](docs/priorities.md) · [本地构建与验收](docs/maintenance.md) · [反馈问题](https://github.com/OneGuoZexin/jianying-local-edit/issues/new/choose)

原创脚本、案例和四个自制素材采用 [MIT](LICENSE)。两个随附的 pyJianYingDraft 模块和演示工程沿用 [Apache-2.0](skills/jianying-local-edit/scripts/formatlib/LICENSE)。详见[上游署名与改动](skills/jianying-local-edit/THIRD_PARTY.md)。不附剪映客户端、字体、预设或第三方运行库。

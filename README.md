# 剪映本地草稿编辑 · Codex Skill

把已经剪到一半的工程交给 Codex，告诉它要改哪几秒。改完后，你可以在 Windows 版剪映专业版里继续手动剪辑。

> 把第 10 秒到第 15 秒的「今天下雨」改成「今天下雨了。」。保留字幕的字号、位置和出入点。先给我看修改前后对照，暂时别写回。

[下载 Skill 安装包](https://github.com/OneGuoZexin/jianying-local-edit/releases/latest/download/jianying-local-edit.zip) · [查看代码](skills/jianying-local-edit) · [反馈问题](https://github.com/OneGuoZexin/jianying-local-edit/issues)

这是一个社区项目。脚本直接操作本机草稿，不需要剪映 MCP，不会自动导出视频。**第一次请在剪映里复制一份草稿，用副本试。**

## 安装

需要 Windows x64、可访问本地文件的 Codex 和 [64 位 Python 3.11](https://www.python.org/downloads/windows/)。在 PowerShell 里运行 `py -3.11 --version` 确认解释器可用。

**方法一 · 直接把下面这段发给 Codex**

```text
请用 $skill-installer 安装这个 GitHub 目录里的 Skill。
https://github.com/OneGuoZexin/jianying-local-edit/tree/main/skills/jianying-local-edit
安装后检查 Python 3.11 是否可用，先别打开或修改我的草稿。
```

**方法二 · 手动安装**

1. 下载上方的 `jianying-local-edit.zip` 并解压。
2. 把里面的 `jianying-local-edit` 文件夹放到 `%USERPROFILE%\.agents\skills\` 下。没有 `skills` 目录就新建一个。若已有同名版本，请先备份并避免重复安装。
3. 确认文件位置为 `%USERPROFILE%\.agents\skills\jianying-local-edit\SKILL.md`。重新打开 Codex，在新对话输入 `$jianying-local-edit`。

[Codex 的 Skill 目录说明](https://learn.chatgpt.com/docs/build-skills) · [安装包和版本记录](https://github.com/OneGuoZexin/jianying-local-edit/releases)

## 第一次用

在剪映中保存并退出目标草稿，等同步完成。把下面的示例路径换成**包含 `draft_content.json` 的副本文件夹**。先让 Codex 只读检查。

```text
请用 $jianying-local-edit 检查 C:\Demo\周末散步_副本。
列出前 20 秒的字幕、片段时间和音轨，告诉我是否缺少运行组件。只读，不写入。
```

接下来可以这样说。

| 目标 | 发给 Codex 的话 |
| --- | --- |
| 修正字幕 | 把第 12 秒的「在见」改为「再见」，保留字号、位置和时长。 |
| 增加字幕 | 参考上一条字幕的样式，在第 16 到 18 秒加一句「明天见」。先检查有没有重叠。 |
| 调整音量 | 只把第二段背景音乐调到当前音量的一半，保留人声。如果有音量关键帧先停下来。 |
| 替换镜头 | 用我指定的新视频换掉第二个镜头，保留原剪点。先核对时长、尺寸和像素格式。 |
| 撤销 | 用上次任务的备份恢复。发现之后还有手动修改就停下，别覆盖。 |

## 写入前后会发生什么

脚本先备份工程目录，在独立目录里生成待写文件和改动清单。核对通过后才写回指定草稿，并回读检查。发现备份后工程被改动、活动时间线副本不一致或文件被占用时，脚本会停止写入。

- **外部素材**不在工程目录备份里。保留原视频和音频，别用同名文件覆盖。
- **隐私**值得留意。脚本在本地读写，Codex 对话和命令输出可能包含路径、文件名或字幕。反馈问题时请删去个人信息，不要上传草稿、备份或完整日志。
- **验收**请在剪映中打开副本，播放改动前后几秒，检查画面、字幕和声音。文件回读只能验证数据。

## 兼容性

| 情况 | 需要准备什么 |
| --- | --- |
| 明文 JSON 草稿 | Python 3.11，基本操作无需额外安装 Python 包。 |
| 需要剪映本地组件的草稿 | 见[运行说明](skills/jianying-local-edit/references/runtime.md)。首次配置需要 7-Zip，可能下载约 703 MB，缓存约 404 MB。安装包内不含剪映或 DLL。 |
| 替换视频或音频 | 需要可从命令行调用的 `ffprobe`，可随 [FFmpeg](https://ffmpeg.org/download.html) 安装。 |
| 逐字动画、多样式字幕、变速与复杂模板 | 内置操作有适用范围，先核对时间线。请勿强行写回不兼容的工程。 |

本项目面向 Windows 剪映专业版已有工程。未验证 macOS、移动端、CapCut 或所有剪映版本。仅处理自己有权编辑的草稿。

## 开发与测试

在仓库根目录运行以下命令。测试会在系统临时目录生成虚构的中文 JSON 草稿，验证字幕编辑、备份、恢复与并发修改保护，无需真实素材。

```powershell
py -3.11 -B -m unittest discover -s tests -v
```

[Skill 指令](skills/jianying-local-edit/SKILL.md) · [计划文件格式](skills/jianying-local-edit/references/operations.md) · [运行与恢复](skills/jianying-local-edit/references/runtime.md)

## 许可与致谢

项目原创部分采用 [MIT 许可](LICENSE)。随附的两个草稿读写模块来自 [aoguai/pyJianYingDraft](https://github.com/aoguai/pyJianYingDraft)，保留 [Apache-2.0 许可](skills/jianying-local-edit/scripts/formatlib/LICENSE)与上游署名。详见[第三方声明](skills/jianying-local-edit/THIRD_PARTY.md)。


## 文字入场动画 · v0.2.0

可以说“把第 8 秒的标题改成『这一年，我去了很多地方』，加 0.5 秒向上滑动入场，保留字体和颜色”。对已有单样式字幕使用 subtitle 的 rise_ms 参数。需要本机已缓存剪映「向上滑动」文字预设，安装包不含预设。已有动画或关键帧时会停止。暂未提供通用转场、蒙版和任意特效操作。详见[剪辑操作](skills/jianying-local-edit/references/operations.md)。

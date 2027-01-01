# 剪映本地草稿编辑 · Jianying Local Edit

**0.4.0 · Windows x64 · Python 3.11 x64**

在这个文件夹打开 PowerShell，先试下方命令。只在独立临时目录安装和练习，已有技能和剪映工程保持原样。第一次无需剪映账号、联网、第三方 Python 包或 FFmpeg。

Open PowerShell in this folder. Run this offline trial on a disposable copy. It does not install into your account, launch Jianying or read personal projects. Use [64-bit Python 3.11](https://www.python.org/downloads/windows/) and its Windows launcher.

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

成功时会看到 `下次在见` 改成 `下次再见` 的预览，`byte_identical` 为 true，表示演示工程已经逐文件恢复。要依次查看、应用和撤销，请看[分步操作](demo/README.md)。[20 个案例](references/examples.md)中的 13–18、20 需另装 [ffprobe](https://ffmpeg.org/download.html)。

Expect the typo correction and `byte_identical: true` after automatic rollback. For a manual pause between steps, see the [walkthrough](demo/README.md). [Cases](references/examples.md) 13–18 and 20 use ffprobe for media replacement.

## 客户端实测 / Client check

案例 20 的独立三轨副本已在 Windows 剪映专业版 12.2.0.15103 成功打开、原速播放并导出 6 秒 MP4，2560 × 1440，30 fps。导出文件中的三段字幕、三次拟音时间均与计划相符。其余示例仅做脚本验证。

**请留意**，剪映启动扫描时可能更新库内其他新草稿的登记元数据，包括草稿 ID。需要原库文件完全不变时，只做离线练习，或在独立的空库环境测试。不要将已有审阅值用于客户端改写过的工程。

Case 20 opened, played at normal speed and exported a six-second MP4 in Jianying Pro 12.2.0.15103 on Windows. The other exercises were tested at the file level. The client may update other drafts' registration metadata during startup. Use an isolated empty library if existing files must remain byte-identical.

## 安装给当前用户 / Optional user install

确认当前用户没有另一个同名技能后，在原解压目录运行 `.\install.cmd --user`。目标为 `%USERPROFILE%\.agents\skills\jianying-local-edit`。若同名目录已存在，安装停止。正式使用前先在剪映中复制草稿，保存并关闭副本。[Skill 操作流程](SKILL.md)包含真实工程的只读检查、备份、试改、写回和恢复。

For a new personal installation only, run `.\install.cmd --user` from the extracted folder. Existing targets are refused. Check for a previously installed copy in custom skill directories first. Save, close and duplicate your project before trying [the editing workflow](SKILL.md). Never post draft files or logs.

- **找不到 py / Missing launcher**　用 `py -0p` 确认版本。也可以用 Python 3.11 的完整路径运行 `install.py --dest` 并传入父目录。
- **版本或缺件 / Incomplete bundle**　运行 `py -3.11 -B -X utf8 .\scripts\doctor.py --json` 检查版本和缺失文件，完整解压后重试。
- **写入被阻止 / Write refused**　保留整个工作目录。先核对草稿和后续手改，切勿强制回滚或删除锁。Preserve the whole job and later edits.
- **可选扩展 / Optional builder**　[新建与效果](references/mate.md)需要额外下载，基本案例不需要。

[MIT](LICENSE) · [第三方声明与素材许可 / Attribution](THIRD_PARTY.md) · [反馈 / Issues](https://github.com/OneGuoZexin/jianying-local-edit/issues)

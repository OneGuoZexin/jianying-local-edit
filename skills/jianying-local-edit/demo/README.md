# Orbit → Tide　从改错字到更换整条短片

这个练习不需要启动剪映。回到上一级有 `SKILL.md` 的目录，在 PowerShell 分段运行。Windows PowerShell 5.1 先把控制台的输出编码切换到 UTF-8，以便读取中文 JSON。

Start in the parent directory containing `SKILL.md`. Use PowerShell on Windows x64 with 64-bit Python 3.11. Cases 01–12 and 19 need no media tools. Install [ffprobe](https://ffmpeg.org/download.html) on PATH for 13–18 and 20. The project is a portable plain-JSON template. Each run creates a fresh draft ID, resolves media to local files and leaves the template alone.

## 1　只看差异 / Preview

```powershell
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$work = Join-Path $env:TEMP ("jy-case-" + [guid]::NewGuid())
$demo = (Resolve-Path .\scripts\demo.py).Path
$preview = py -3.11 -B -X utf8 $demo preview 01 --work "$work" | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or !$preview.review) { throw "Preview failed" }
Get-Content -Encoding UTF8 "$work\preview.txt"
```

应看到 `下次在见 → 下次再见`，两边均为 4.200–5.800 秒。`$preview.preview_unchanged` 应为 True。到这里可以停止，`copy` 里的字幕仍含错字。输入 `$work` 查看本次目录。若要改用综合案例，重新运行上段并将 01 改为 20。

Check the old and new captions, identical timing and `preview_unchanged`. Stop here to keep the copy unchanged. To switch themes instead, start with a new workspace and use 20 in place of 01.

## 2　核对后应用到副本 / Apply to the copy

```powershell
py -3.11 -B -X utf8 $demo apply --work "$work" --review $preview.review
```

应看到 `verified` 为 true、`tracks` 中末句为「下次再见」。若另开终端，请将 `$work` 和 `$demo` 设回原路径，用 `preview.txt` 末尾核对过的值代替 `$preview.review`。应用后可保留 `copy` 与旁边的 `media`，不要移动媒体或把工程注册到工作草稿库。退出任何编辑器再恢复。

Verify the returned tracks. The final caption should read 下次再见. Keep the folder in place. The copy references its sibling media by absolute path. In a new shell use the original paths and the reviewed value from the last line of `preview.txt`.

## 3　撤销并比较每个文件 / Restore and compare

```powershell
py -3.11 -B -X utf8 $demo restore --work "$work" --review $preview.review
```

`byte_identical: true` 表示副本工程的文件集合和每个文件的 SHA-256 与预览前完全相同。若副本被手改，保留整个目录，切勿强行覆盖。演示命令没有接收用户草稿的参数。

If the copy has changed independently, stop and preserve the entire workspace. A successful restore compares the full draft file set and its hashes. This checks files only. Client playback and export require separate verification. A fresh client copy of case 20 passed on Windows 12.2.0.15103. See the [client check and library precautions](../README.md).

## 去哪里找文件 / Files

| 路径 | 用途 |
| --- | --- |
| [project](project) · [media](media) | 包内的三轨模板与四个原始文件。模板路径需由命令绑定，不能直接拖入工作草稿库。 |
| `$work\copy` · `$work\media` | 本次可编辑工程和四份独立素材。由脚本生成绝对路径。 |
| `$work\plan.json` · `preview.txt` | 可读的操作计划与差异。 |
| `$work\job` | 原始备份、暂存文件、审阅清单及写入记录。保留完整目录。 |

[20 个案例 / All exercises](../references/examples.md) · [技能流程 / Skill](../SKILL.md) · [版权及改动 / Attribution](../THIRD_PARTY.md)

The original four media files are MIT-licensed. The two JSON files are modified template outputs from capcut-mate under Apache-2.0. The project uses local assets, normalized IDs and timestamps, blank font paths and relocatable media references.

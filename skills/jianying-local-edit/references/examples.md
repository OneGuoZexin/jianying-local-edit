# 20 个可运行的剪辑案例 · 20 hands-on edits

在含 `SKILL.md` 的目录打开 PowerShell。每个案例从同一条 6 秒、30 fps 的三轨短片开始。画面和声音的提示点在 1、3、5 秒。片尾故意留了一个错字，每个任务只动指定内容。先试 01 校字，再试 10 听音量差异，有 ffprobe 时用 20 把整条短片改成水滴主题。

Each command below creates a new local workspace, previews the edit, applies it to a disposable copy and rolls it back. The flags `preview_unchanged`, `applied`, `restored` and `byte_identical` in the result should be true. Replace `run` with `preview` to stop before writing, then use [the step-by-step guide](../demo/README.md). Each exercise is independent. The last caption contains an intentional typo.

- **准备**　在技能目录运行一次下方设置。后面的每一行命令都可以单独执行。重复同一案例时重新生成 `$lab`。
- **查看**　每次执行后打开对应目录的 `preview.txt`，对照前后文本、秒数和增益。`plan.json` 是实际计划，`job/staged` 只含改动文件。要留下应用后的副本，改用分步流程。
- **换成自己的项目**　先在剪映中复制并关闭草稿，再用 [inspect](../SKILL.md) 取真实 ID、原文、帧率和素材名。按[操作说明](operations.md)重写计划。演示的 ID 和绝对路径只在对应练习里有效。
- **时码**　帧号从 0 开始，左闭右开。源区间 `source_us` 为微秒入点、时长。详情见[案例数据](../demo/cases.json)。`intro/outro` 是首尾字幕，`shot/sfx` 是视频和音效。脚本会替换别名与相对路径。

Run this setup once from the skill directory. Set a new `$lab` to repeat the same number. Read `preview.txt` and `plan.json` in the numbered subfolder. Frame intervals are half-open at 30 fps. Never reuse demo IDs or paths on a personal draft.

```powershell
$lab = Join-Path $env:TEMP ("jy-lab-" + [guid]::NewGuid())
$demo = (Resolve-Path .\scripts\demo.py).Path
```

## 01　只修片尾错字 / Fix one typo

4.2–5.8 秒的「下次在见」变为「下次再见」，起止帧、字号和片头不变。

`subtitle`

```powershell
py -3.11 -B -X utf8 $demo run 01 --work "$lab\01"
```

## 02　给片头加双语断行 / Stack two languages

片头同一条字幕分为中英文两行，中文在上。回读有换行，轨道仍只有两段字幕。

`subtitle`

```powershell
py -3.11 -B -X utf8 $demo run 02 --work "$lab\02"
```

## 03　补上第二次提示 / Fill a missing cue

在中间空白插入「再次交会」，覆盖 3 秒脉冲。原片头和片尾时间不动。

`insert_subtitle`

```powershell
py -3.11 -B -X utf8 $demo run 03 --work "$lab\03"
```

## 04　用两张短卡做倒数 / Count down to the second pulse

第 54–72 帧显示「二」，第 72–90 帧显示「一」。第 90 帧脉冲响起时字幕正好消失。

`insert_subtitle`

```powershell
py -3.11 -B -X utf8 $demo run 04 --work "$lab\04"
```

## 05　先改标题，再借用样式 / Reuse a revised caption

片头改成「第一圈」后，插入项的 old 要写「第一圈」。3 秒处是独立的「第二圈」。

`subtitle` · `insert_subtitle`

```powershell
py -3.11 -B -X utf8 $demo run 05 --work "$lab\05"
```

## 06　给片头多留阅读时间 / Extend a reading window

只把片头出点从 1.8 秒延到 2.4 秒，入点保持 0.2 秒，音轨不移动。

`timing`

```powershell
py -3.11 -B -X utf8 $demo run 06 --work "$lab\06"
```

## 07　让片尾卡在最后一击 / Snap an outro to a hit

片尾字幕由第 150 帧开始，持续到第 180 帧前。最后一次提示音和字幕同起。

`timing`

```powershell
py -3.11 -B -X utf8 $demo run 07 --work "$lab\07"
```

## 08　用一句话接力换行 / Split a sentence at its pause

把原片头拆成前后两段。「看那颗星」在 1.4 秒退场，「正沿轨道运行」同帧接上。

`subtitle` · `insert_subtitle`

```powershell
py -3.11 -B -X utf8 $demo run 08 --work "$lab\08"
```

## 09　让拟音晚三帧 / Delay sound by three frames

音轨整体后移 100 毫秒，故意制造延迟以练习辨别音画偏差。源入点和 5.5 秒长度不变。

`timing`

```powershell
py -3.11 -B -X utf8 $demo run 09 --work "$lab\09"
```

## 10　给解说腾出音量 / Halve a non-unity gain

把音轨绝对增益从 0.8 改为 0.4。画面和字幕不变，源 WAV 也不改变。

`volume`

```powershell
py -3.11 -B -X utf8 $demo run 10 --work "$lab\10"
```

## 11　制作静音展厅版 / Caption a silent display

音轨保留但静音。用三条文字提示替代三次声音，中间一条由片头样式生成。

`volume` · `insert_subtitle` · `subtitle`

```powershell
py -3.11 -B -X utf8 $demo run 11 --work "$lab\11"
```

## 12　让两个字幕避开画面动作 / Clear the screen at impact

片头提前到第 0–24 帧，片尾调到第 156–180 帧，三个动作点都不压字。

`timing`

```powershell
py -3.11 -B -X utf8 $demo run 12 --work "$lab\12"
```

## 13　试换整条画面 / Audition alternate footage

只将 orbit.mp4 替为 tide.mp4。核对素材库同步改名、片长仍是 6 秒，故意保留原字幕和声音供 A/B 比较。

`replace` · 需 ffprobe

```powershell
py -3.11 -B -X utf8 $demo run 13 --work "$lab\13"
```

## 14　试听另一种音色 / Audition a second sound

画面不动，换成 drop.wav。源文件 6 秒，只用前 5.5 秒，保留 0.8 的增益。

`replace` · 需 ffprobe

```powershell
py -3.11 -B -X utf8 $demo run 14 --work "$lab\14"
```

## 15　给落水声做提前量 / Pre-lap replacement audio

从 drop.wav 的 0.2 秒切入，仍占时间线 0–5.5 秒。第一个水滴提前到 0.8 秒，检查源入点和目标入点的区别。

`replace` · 需 ffprobe

```powershell
py -3.11 -B -X utf8 $demo run 15 --work "$lab\15"
```

## 16　只保留收尾的一滴水 / Isolate the last drop

画面换成水波。只截取源声音 4–6 秒并放回同一位置，前 4 秒无声，最后一滴在 5 秒。

`replace` · 需 ffprobe

```powershell
py -3.11 -B -X utf8 $demo run 16 --work "$lab\16"
```

## 17　换音效后单独压低 / Set gain after a relink

更换为 drop.wav 后以新文件名核对下一步。音轨绝对增益改为 0.35，检查两次操作指向同一片段。

`replace` · `volume` · 需 ffprobe

```powershell
py -3.11 -B -X utf8 $demo run 17 --work "$lab\17"
```

## 18　把尾音移到片头做预告 / Move a tail sound to the head

取源 4.5–5.5 秒填入片头 0.5–1.5 秒，第一击同时出现「先听一滴水」。只保留这一秒音频。

`replace` · `subtitle` · 需 ffprobe

```powershell
py -3.11 -B -X utf8 $demo run 18 --work "$lab\18"
```

## 19　出一版英文节拍提示 / Localize all three cues

三句英文分别在动作前 0.2 秒入场，每句 24 帧。按时间排序，保留原有两段 ID。

`insert_subtitle` · `subtitle`

```powershell
py -3.11 -B -X utf8 $demo run 19 --work "$lab\19"
```

## 20　整条改成潮汐短片 / Re-cut the sequence as Tide

画面与声音成对换成 tide.mp4 和 drop.wav，增益设为 0.65。三次落点的字幕依次为「第一滴」「涟漪散开」「水面又静了」，最后一句从 5.2 秒开始。

`replace` · `volume` · `insert_subtitle` · `subtitle` · 需 ffprobe

```powershell
py -3.11 -B -X utf8 $demo run 20 --work "$lab\20"
```

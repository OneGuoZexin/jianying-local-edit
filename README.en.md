# Jianying Local Edit

[简体中文](README.md) · [Installation](docs/installation.md) · [20 exercises](skills/jianying-local-edit/references/examples.md) · [Test matrix](docs/compatibility.md) · [Troubleshooting](docs/troubleshooting.md) · [Contributing](CONTRIBUTING.md)

Edit a **copy** of a local Jianying Pro project on Windows. Ask Codex to correct a caption, replace a shot, move a sound or set its gain. Inspect the changes before writing, then restore the backup if you need to undo the edit. You can also run the exercises from PowerShell without Codex.

> Fix the typo in the last caption. Keep the wording of every other line, the font size and the cut points. Show me the diff first.

[![Case 20 shows the orbit scene before the edit and the water scene after it](docs/compare.jpg)](docs/case-20.mp4)

[Watch the 12-second comparison](docs/case-20.mp4). The first six seconds show the original timeline. The next six use replacement footage, sound and captions from case 20. FFmpeg rendered this illustration from the draft values. A separate six-second copy of case 20 opened, played at normal speed and exported successfully in Jianying Pro 12.2.0.15103 on Windows. See [client checks and limitations](docs/compatibility.md).

[Download v0.4.0](https://github.com/OneGuoZexin/jianying-local-edit/releases/download/v0.4.0/jianying-local-edit.zip) · [Release notes and SHA-256 checksums](https://github.com/OneGuoZexin/jianying-local-edit/releases/tag/v0.4.0)

This independent community project runs the basic workflow offline without a Jianying account, MCP or credits. It does not launch the editor or automatically export video.

## Try it without a personal project

Use Windows x64, PowerShell and [64-bit CPython 3.11](https://www.python.org/downloads/windows/) with the Windows launcher. Open a terminal in the directory containing `SKILL.md` and `install.cmd`. In the source tree that is [skills/jianying-local-edit](skills/jianying-local-edit/). The standalone ZIP contains a single `jianying-local-edit` directory.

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

The installer creates a new isolated directory and tests a disposable draft. Case 01 then fixes one Chinese homophone in a copy of the three-track demo, reads the change back and rolls it back. Look for this line in the preview.

```text
subtitle        "下次在见"  4.200–5.800s → "下次再见"  4.200–5.800s
```

Expect `preview_unchanged`, `applied`, `restored` and `byte_identical` to be true. The final check compares the complete draft file set and the SHA-256 of each file. The isolated installation stays outside the personal skills directory.

## Pause for review

In the same session, preview a 50% gain reduction in a fresh workspace. This step leaves the copy untouched.

```powershell
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$work = Join-Path $trial '10'
$demo = Join-Path $sk 'scripts\demo.py'
$preview = py -3.11 -B -X utf8 $demo preview 10 --work "$work" | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or !$preview.review) { throw "Preview failed" }
Get-Content -Encoding UTF8 "$work\preview.txt"
```

Check for `pulse.wav  0.8 → 0.4`. The gain field is absolute. Apply the reviewed change to the copy when ready and inspect the returned audio track.

```powershell
py -3.11 -B -X utf8 $demo apply --work "$work" --review $preview.review
```

To undo it, use the same workspace and review value before making other changes.

```powershell
py -3.11 -B -X utf8 $demo restore --work "$work" --review $preview.review
```

Keep `copy` with its sibling `media` in place. The generated copy references local media by absolute path. See the [walkthrough](skills/jianying-local-edit/demo/README.md) for the file layout and recovery steps.

## Choose an exercise

| Goal | Cases | Extra tools |
| --- | --- | --- |
| Fix a typo, stack two languages, insert a cue or a countdown, reuse a revised style | 01–05 | None |
| Extend a reading window, align a caption to a hit, split a sentence or clear the picture at impact | 06–08, 12 | None |
| Delay sound, halve its gain, caption a muted display or localize the cues | 09–11, 19 | None |
| Swap footage, replace audio, trim a source, isolate a splash or move a tail sound to the head | 13–18 | [ffprobe](https://ffmpeg.org/download.html) |
| Rebuild Orbit as Tide, with linked picture, sound and caption changes | 20 | ffprobe |

[Exercise commands](skills/jianying-local-edit/references/examples.md) · [Machine-readable plans](skills/jianying-local-edit/demo/cases.json) · [Media and sync cues](docs/media.md)

## Use with a project of your own

**Library scan warning.** Client startup may update metadata such as project IDs for other newly registered drafts in the same library. Use a separate empty environment for client testing if the existing library must stay byte-identical. The offline exercises never launch Jianying.

1. Check for existing installations in custom skill folders. For a new personal install run `.\install.cmd --user` in the extracted skill folder. The installer refuses existing targets under `%USERPROFILE%\.agents\skills\jianying-local-edit`. See [installation](docs/installation.md).
2. Duplicate the draft in Jianying, save and close the copy, and pause syncing. Keep all external media. Select the copy containing `draft_content.json`.
3. Ask Codex to inspect first. Identify the target by its segment ID and exact old value. Use a new job outside the draft, back up, stage a plan, review, then explicitly authorize writing. Stop if a lock, newer edit or inconsistent mirror is reported.
4. Reopen the copy in Jianying and play the surrounding seconds at normal speed. Backups exclude external media. Never publish raw logs, paths, backups or captions.

```text
Use $jianying-local-edit to inspect the first 20 seconds of my selected draft copy.
List captions, time ranges and audio levels. Do not write or upload anything.
```

The bundled examples use plain JSON. Other formats may require extra local components. Timed text, complex styles, shared references and keyframes have editing restrictions. The optional [builder](skills/jianying-local-edit/references/mate.md) downloads pinned capcut-mate and pymediainfo components to create new multitrack drafts with highlights and effects. Native resources and permissions depend on the client. Some advanced references are in Chinese.

[Operations](skills/jianying-local-edit/references/operations.md) · [Runtime and recovery](skills/jianying-local-edit/references/runtime.md) · [Compatibility and untested versions](docs/compatibility.md) · [Known issues](docs/priorities.md) · [Local build](docs/maintenance.md) · [Report a problem](https://github.com/OneGuoZexin/jianying-local-edit/issues/new/choose)

## License

First-party scripts, exercises and the four original media files use the [MIT license](LICENSE). Two vendored pyJianYingDraft files and the modified JSON project templates use [Apache-2.0](skills/jianying-local-edit/scripts/formatlib/LICENSE). See [attribution and modifications](skills/jianying-local-edit/THIRD_PARTY.md). This package includes no client, native presets, fonts or third-party runtime binaries.

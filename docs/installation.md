# 离线安装 · Offline installation

先准备 Windows x64 和 64 位 CPython 3.11。解压可信的完整压缩包。在有 `SKILL.md` 和 `install.py` 的文件夹里打开 PowerShell。仓库源码里的相对路径是 `skills/jianying-local-edit`，独立技能包里是 `jianying-local-edit`。以下命令按顺序运行，遇到错误请停下。

On Windows x64 with 64-bit CPython 3.11, extract the whole package from a trusted source. Open PowerShell beside `SKILL.md` and `install.py`. In a source checkout, enter `skills/jianying-local-edit`. In the standalone ZIP, enter `jianying-local-edit`. Stop on the first error.

## 先试装到独立目录 · Try an isolated copy

```powershell
py -3.11 -B -X utf8 .\scripts\doctor.py
$parent = Join-Path $env:TEMP ("jy-test-" + [guid]::NewGuid())
py -3.11 -B -X utf8 .\install.py --dest "$parent"
$sk = Join-Path $parent 'jianying-local-edit'
$work = Join-Path $parent 'case-01'
py -3.11 -B -X utf8 "$sk\scripts\demo.py" run 01 --work "$work"
```

安装程序自动在指定父目录下新建 `jianying-local-edit`。它只复制清单中的文件，先在临时目录用合成草稿自检，检查通过后才将目录改为正式名称。试装不会在 Codex 中注册技能。案例用独立工作目录，详见[演示说明](../skills/jianying-local-edit/demo/README.md)。

The installer copies only listed files into a staging directory, exercises a synthetic timeline and then renames that directory to `jianying-local-edit`. The trial stays outside the user's skills folder. Run each case in a new work directory. See the [demo guide](../skills/jianying-local-edit/demo/README.md).

## 正式安装 · Install for your account

在原解压目录执行下列命令之一。安装位置为 `%USERPROFILE%\.agents\skills\jianying-local-edit`。如果已有同名技能或自定义技能目录，先保留原件并检查当前加载位置，避免安装两份。试装可随时使用新的父目录。更新时先备份本地修改，确认新副本通过测试后再手动切换。

Run either command in the extracted source folder. The target is `%USERPROFILE%\.agents\skills\jianying-local-edit`. Check for a custom skills directory or an existing installation first. Keep local edits backed up, test in a separate parent folder and switch manually when ready.

```powershell
.\install.cmd --user
```

```powershell
py -3.11 -B -X utf8 .\install.py --user
```

没有参数时不会安装。已有同名文件、空目录或技能时安装会停止。安装过程不下载组件，不需要管理员权限，也不会扫描用户草稿。若没有 `py` 启动器，可用 Python 3.11 可执行文件的绝对路径运行，例如在 PowerShell 中使用 `& "$python311"` 替代 `py -3.11`，其中 `$python311` 指向选定解释器。

An explicit destination is required. Installation stops if the target exists, even when empty. No downloads, elevation or draft search are required. If the Python launcher is unavailable, set `$python311` to the full path of the 3.11 executable and replace `py -3.11` with `& "$python311"` in PowerShell.

## 怎么读结果 · Read the checks

| 检查 · Check | 结果 · Interpretation |
| --- | --- |
| `scripts/doctor.py --json` | 输出不带本地路径的环境及文件检查结果。缺文件、链接、架构或版本不符时退出码为 1。 / Reports environment and file checks without local paths. Missing files, links or unsupported systems return 1. |
| `ffprobe_found` | 只检查是否能定位该命令。基础流程可用，替换媒体前应另行运行 `ffprobe -version`。 / Optional. Discovery alone does not verify functionality. Check the version before replacing media. |
| `scripts/check_install.py` | 用临时 JSON 草稿检查备份、试改、写入、回读与恢复。 / Tests backup, staging, apply, readback and restore on temporary JSON files. |
| `install.py` | 成功返回 0。缺少目标参数返回 2。预检、自检或安装失败返回非零。 / Returns 0 on success, 2 for missing arguments, nonzero for any failure. |

预检不验证压缩包来源，脚本测试也无法确认剪映客户端能否播放。分享反馈前仅保留所需字段，请勿公开安装输出中的路径。遇到问题见[排错指南](troubleshooting.md)。

Preflight does not authenticate the ZIP. Script tests do not confirm playback in Jianying. Share only relevant report fields and keep installation paths private. See [troubleshooting](troubleshooting.md).

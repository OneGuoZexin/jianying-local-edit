# 维护与本地打包 · Local builds

从仓库根目录开始，使用 Windows x64 与 CPython 3.11。测试只操作临时合成工程。对照 [实测矩阵](compatibility.md) 记录机器环境和跳过项。构建不会读用户技能目录、上传或创建 Git 标签。

```powershell
py -3.11 -B -X utf8 -m unittest discover -s tests -v
if ($LASTEXITCODE) { throw "Tests failed" }
$out = Join-Path $env:TEMP ("jy-package-" + [guid]::NewGuid())
py -3.11 -B -X utf8 tools/package.py --out "$out"
if ($LASTEXITCODE) { throw "Packaging failed" }
py -3.11 -B -X utf8 tools/verify_zip.py "$out" --no-probe
if ($LASTEXITCODE) { throw "Minimal install failed" }
py -3.11 -B -X utf8 tools/verify_zip.py "$out"
```

## 验收标准

1. [打包脚本](../tools/package.py)按[安装清单](../skills/jianying-local-edit/scripts/doctor.py)和源码清单分别写两个 ZIP 及 `SHA256SUMS.txt`。固定顺序、归档时间和权限，保留第三方模块的原始字节，其他文本统一换行。相同 Python、zlib、输入文件和媒体应得到相同结果。输出必须是新目录。
2. [验收脚本](../tools/verify_zip.py)只用于自己构建的可信包。校验两包的哈希、成员数和逐字节内容，从解压后的独立包在中文空格路径试装，再试同名安装并要求拒绝。每例执行 preview、apply、独立 inspect 和 restore，核对模板、安装目录、草稿文件和备份。未安装 ffprobe 时 7 个替换案例必须在创建目录前被拒绝。只有可用时才能记入替换通过数。
3. 没有可选新建扩展时单元测试会报告跳过。运行完整套件需要 [capcut-mate 扩展](../skills/jianying-local-edit/references/mate.md)、FFmpeg 和 ffprobe。GitHub [Windows 工作流](../.github/workflows/windows.yml)只负责验证，不上传包。未在托管 Runner 实跑时不要写成 CI 已通过。
4. 变更打包内容时同步更新两个显式清单。核查 `git status --short`、`git diff --check` 和新增文件。扫描是辅助措施，另查授权来源、文本、素材及容器元数据。不要复制任务目录、私有导出脚本、真实工程、缓存、字体或二进制运行库。

## 如何重建演示

[媒体生成步骤](media.md)只供维护者使用。可选扩展已经校验后，用 `py -3.11 -B -X utf8 tools/make_project.py` 根据随包素材重建两个固定 JSON 模板。**此命令会重写仓库内的演示模板**，先在独立工作副本运行，再核对差异。检查字体和路径已清空或相对化。维护上游许可和改动记录，见[第三方声明](../skills/jianying-local-edit/THIRD_PARTY.md)。

若要制作首页演示，在 Windows 上使用含 drawtext、libx264 的 FFmpeg、ffprobe 和本机微软雅黑粗体。运行 `py -3.11 -B -X utf8 tools/preview.py --out "$out\comparison"`。输出仅用于案例 20，字幕样式由 FFmpeg 绘制。核对 12 秒、360 帧，前后各 6 秒，前半 1、3、5 秒为脉冲，后半 7、9、11 秒为落水。原片故意保留的错字由案例 01 演示修复。

## English

Run the commands above from the repository root. Each build writes a standalone skill, a complete source archive and a SHA-256 list to a new directory. The verifier compares both archives with the source tree, installs the skill in a temporary location and refuses a second install. It then stages, applies, inspects and restores each example through separate CLI processes. Use `--no-probe` to test all 13 basic cases and seven refusals without media tools. Run again with ffprobe for full coverage. The optional builder suite needs its verified runtime and FFmpeg. Record any skips. No workflow here publishes packages.

Only regenerate templates in a working copy. `tools/make_project.py` overwrites the two example JSON files. `tools/preview.py` creates a fresh comparison directory with a preview and a still using FFmpeg and a local Windows font. Media, previews and tests do not establish client compatibility.

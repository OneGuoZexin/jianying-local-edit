# 贡献指南 · Contributing

欢迎提交能用合成数据复现的问题、小范围修复和文档改进。先看[排错指南](docs/troubleshooting.md)和[维护优先级](docs/priorities.md)。[问题表单](.github/ISSUE_TEMPLATE/bug_report.yml)和[功能表单](.github/ISSUE_TEMPLATE/feature_request.yml)列出了复现所需的信息。

We welcome synthetic reproductions, focused fixes and documentation improvements. Check [troubleshooting](docs/troubleshooting.md) and [priorities](docs/priorities.md) first. Describe one task, what should change and what must stay untouched.

## 从隔离环境开始 · Isolated checks

在 Windows x64 上使用 64 位 CPython 3.11。在仓库根目录打开 PowerShell，逐条执行。命令失败就停下查看退出码。以下安装仅写入新建的临时父目录。

Run each command from the repository root in PowerShell. Stop at the first nonzero exit code. Use a new scratch directory for every run.

```powershell
$src = (Resolve-Path .\skills\jianying-local-edit).Path
$trial = Join-Path $env:TEMP ("jy-test-" + [guid]::NewGuid())
$parent = Join-Path $trial 'test skills'
$sk = Join-Path $parent 'jianying-local-edit'
py -3.11 -B -X utf8 "$src\install.py" --dest "$parent"
py -3.11 -B -X utf8 "$sk\scripts\doctor.py" --json
py -3.11 -B -X utf8 "$sk\scripts\demo.py" run 01 --work "$trial\case 01"
py -3.11 -B -X utf8 -m unittest discover -s tests -v
```

- 媒体替换需要 `ffprobe`。可选新建组件的合成测试还用到 FFmpeg 和已校验的[扩展](skills/jianying-local-edit/references/mate.md)。记录跳过项及原因。未运行的测试不能记作通过。
- 将案例加入[演示目录](skills/jianying-local-edit/demo/)时，提供虚构输入、计划、预期变化和保持不变的字段。若增加随包文件，核对安装允许清单和 ZIP 里的内容，在解压副本再次运行。
- 变更写入逻辑时，至少验证预览不改变目标、只写副本、未选字段保留、撤销后文件逐字节一致，并验证后续手改会阻止覆盖。新失败路径应包含负向测试。

Media replacement needs `ffprobe`. Optional builder tests also need FFmpeg and the verified extension. Report skipped tests explicitly. When adding packaged files, verify the installer allowlist, extract the ZIP and rerun the case. For write changes, test a read-only preview, edits limited to the copy, unchanged unrelated fields, byte-for-byte restoration and refusal to overwrite later edits. Include a negative test.

## 如何提交证据 · Evidence

1. 说明受影响的版本、案例编号、可复现命令与结果。区分脚本回读、媒体解码、客户端打开、原速播放和导出。未测项写“未测”。
2. 只使用有再分发权的合成素材。新增第三方内容请记录上游链接、固定版本、许可、署名及改动，保留对应许可文件。参考[第三方声明](skills/jianying-local-edit/THIRD_PARTY.md)。
3. 查看 `git status --short`、`git diff --check`、`git diff --cached` 和新增文件内容。不要提交真实草稿、导出记录、完整日志、任务目录、用户路径、令牌、本机效果缓存或客户端二进制文件。
4. 在 [PR 模板](.github/PULL_REQUEST_TEMPLATE.md) 中列明影响范围、已测和未测项、风险以及恢复方式。文档改动也请运行其中新增的命令。

Include versions, cases and concise results. Separate CLI read-back, media decode, client opening, playback and export. Mark untested steps. Keep upstream notices and licenses, pin dependencies and record modifications. Inspect tracked and newly added files. Exclude personal data, review tokens, draft backups, client caches and binaries. Follow the [PR checklist](.github/PULL_REQUEST_TEMPLATE.md).

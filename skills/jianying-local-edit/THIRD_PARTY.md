# 第三方声明

`scripts/formatlib/` 下的以下两个文件来自 [aoguai/pyJianYingDraft](https://github.com/aoguai/pyJianYingDraft/tree/405e8bdf953d08c1ce958eed0ec5dd68c9659940)，与所列提交中的源文件内容一致。

- [draft_codec.py](https://github.com/aoguai/pyJianYingDraft/blob/405e8bdf953d08c1ce958eed0ec5dd68c9659940/pyJianYingDraft/draft_codec.py)
- [draft_crypto.py](https://github.com/aoguai/pyJianYingDraft/blob/405e8bdf953d08c1ce958eed0ec5dd68c9659940/pyJianYingDraft/draft_crypto.py)

Copyright 2024 Gary Guan

Copyright 2026 aoguai

这两个文件使用 [Apache License 2.0](scripts/formatlib/LICENSE)。本项目原创内容使用 [MIT 许可](LICENSE)。

本项目没有打包剪映客户端、运行组件、7-Zip 或 FFmpeg。剪映及其商标归相关权利人所有。本项目由社区独立维护。

## 可选的新建组件

`mate_setup.py` 从 [Hommy-master/capcut-mate 的固定提交](https://github.com/Hommy-master/capcut-mate/tree/c2557cad9f8899f9be5e508b1881841a9494ab1f) 按需获取库和索引。上游采用 Apache-2.0，安装目录保留原始 LICENSE 和 NOTICE。安装器将草稿库置于 matejy 命名空间，仅启用本地草稿生成，关闭 GUI 导入并标记改动。安装器同时从 PyPI 获取 [pymediainfo 7.0.1](https://pypi.org/project/pymediainfo/7.0.1/) 的 Windows x64 wheel 并保留包内许可。本仓库不分发上述 Python 库、wheel 或资源索引。索引中的剪映资源、字体或预设不适用本项目的 MIT 许可。

## 演示工程与素材 · Demo project and media

[演示工程](demo/project)里的两个 JSON 文件由 [capcut-mate](https://github.com/Hommy-master/capcut-mate/tree/c2557cad9f8899f9be5e508b1881841a9494ab1f) 生成，沿用上游模板和 [Apache-2.0](scripts/formatlib/LICENSE)。本项目增加三条轨道、字幕和原创素材引用，统一 ID 和时间戳，移除机器路径并改为便携相对路径。上游 [NOTICE](https://github.com/Hommy-master/capcut-mate/blob/c2557cad9f8899f9be5e508b1881841a9494ab1f/NOTICE) 的署名见下文。

> pyJianYingDraft
>
> Copyright 2024 Gary Guan
>
> Licensed under the Apache License, Version 2.0.
>
> This project includes modifications and additional code created by Hommy.
>
> Copyright 2026 Hommy.
>
> Also licensed under the Apache License, Version 2.0.

The two JSON files in [demo/project](demo/project) are modified outputs of capcut-mate's templates. Changes include new tracks and captions, original media references, normalized IDs and timestamps, cleared font paths and portable relative paths. The upstream attribution above and [Apache-2.0 license](scripts/formatlib/LICENSE) apply. The two formatlib modules above are unchanged. The original [four media files](demo/media), exercise definitions and first-party scripts are covered by the [MIT license](LICENSE). No third-party video, recordings, fonts, native presets, FFmpeg binaries or client components are included.

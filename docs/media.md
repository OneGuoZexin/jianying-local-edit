# 演示素材和同步点 / Demo media and sync cues

[演示目录](../skills/jianying-local-edit/demo/media)有两对可互换的素材。每个文件长 **6 秒**。视频本身无声，便于在独立音轨上试听替换、移位、增益和回滚。把一对素材都放在时间线零点，以原速播放。

| 视频 | 独立音效 | 对齐时看到和听到的内容 |
| --- | --- | --- |
| [orbit.mp4](../skills/jianying-local-edit/demo/media/orbit.mp4) | [pulse.wav](../skills/jianying-local-edit/demo/media/pulse.wav) | 金色光点按右、左、右的顺序经过两侧的菱形标记，每次亮起时有一次低频脉冲。 |
| [tide.mp4](../skills/jianying-local-edit/demo/media/tide.mp4) | [drop.wav](../skills/jianying-local-edit/demo/media/drop.wav) | 水滴触水，水面亮起，气泡声与第一圈涟漪同时出现。 |

三次声画事件从 **1.000、3.000、5.000 秒**开始。按零起算，视频帧号为 30、90、150，音效攻击段从样本 48000、144000、240000 的零振幅起点开始，后一采样点出现非零值。替换素材时保持入点、剪点和播放速度不变，就可以用同一组时间检查。可在画面下部加白色字幕。

- MP4 只有一条 H.264 视频流，1280 × 720，30 fps，180 帧，yuv420p。
- WAV 是单声道 PCM，48 kHz，16 位，每个 288000 个样本，峰值约 −10.31 dBFS。
- 检查范围包括文件解码、画面抽帧和 WAV 波形。请在使用的剪映版本里另行确认实际播放。

## 单独试听 / Preview a pair

有 FFmpeg 时，从仓库根目录运行。命令会另存一份临时预览，保留原素材。若同名文件已存在，`-n` 会停止写入。

```powershell
$m = '.\skills\jianying-local-edit\demo\media'
ffmpeg -n -i "$m\orbit.mp4" -i "$m\pulse.wav" -map 0:v:0 -map 1:a:0 -c:v copy -c:a pcm_s16le "$env:TEMP\orbit-check.mkv"
```

用支持 MKV 的播放器打开输出。试听另一对时，将三个文件名分别换为 `tide.mp4`、`drop.wav`、`tide-check.mkv`。

## 重新生成 / Rebuild

使用演示包时可以跳过本节。四件素材由 [make_media.py](../tools/make_media.py) 用几何图形、程序纹理和合成拟音生成。没有外部媒体、录音、字体或客户端预设。生成器及这四件素材采用项目的 [MIT 许可](../LICENSE)，再分发时请附带许可和版权声明。

以下仅供维护者从源码重建。本次生成环境使用 Python 3.11、NumPy 2.3.5、OpenCV 4.10.0 及带 libx264 的 FFmpeg 8.1.1。在独立环境安装依赖时，pip 会联网。脚本只接受新建的输出目录。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy==2.3.5 opencv-python-headless==4.10.0.84
.\.venv\Scripts\python.exe -B .\tools\make_media.py --out "$env:TEMP\jy-demo-media-rebuilt"
```

编码器版本和平台差异可能改变文件哈希。比对时先核对媒体参数、动作和同步点。请勿替换正在被其他项目引用的素材。

## English

Pair **orbit.mp4 + pulse.wav** for a satellite crossing the right, left and right markers, or **tide.mp4 + drop.wav** for three splashes. Place both files at zero and play at normal speed. The flash and the onset of the effect coincide at 1, 3 and 5 seconds, frames 30, 90 and 150 counting from zero. Each six-second clip has one silent H.264 picture stream at 1280 × 720, 30 fps, yuv420p. Each six-second mono WAV has 288000 samples of 16-bit PCM at 48 kHz.

The first command above makes a separate MKV preview in the temporary folder. File checks cover decoding, sampled frames and sound timing. Check actual playback in your editor separately.

The original generator and its four outputs use the project’s [MIT license](../LICENSE). Include the license and copyright notice when redistributing them. No external media, recordings, fonts or client assets are used. The second command block is optional and requires pip network access and FFmpeg with libx264. Run it from the source repository with a new output directory. Encoded bytes can differ across machines.

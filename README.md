# 袈裟 · 空相

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![NumPy](https://img.shields.io/badge/NumPy-013243?logo=numpy&logoColor=white)](https://numpy.org/)
[![OpenGL 3.3](https://img.shields.io/badge/OpenGL-3.3-5586A4?logo=opengl&logoColor=white)](https://www.khronos.org/opengl/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![NVIDIA NVENC](https://img.shields.io/badge/NVIDIA-NVENC-527D00?logo=nvidia&logoColor=white)](https://developer.nvidia.com/video-codec-sdk)
[![Node.js 22+](https://img.shields.io/badge/Node.js-22%2B-339933?logo=nodedotjs&logoColor=white)](https://nodejs.org/)
[![uv](https://img.shields.io/badge/uv-DE5FE9?logo=uv&logoColor=white)](https://docs.astral.sh/uv/)

卦者灵风《袈裟》的独立音乐 PV。岸上，一件红袈裟悬在金环前；水面先后两次映出不属于衣架的肩影。v4「水影版」用 OpenGL 绘制场景，把汉字和拼音排在同一条词轴上，唱到哪个词，两行就一起亮金。

[下载 v4 成片、B 站封面和三个候选标题](https://github.com/SomeVincentZyuMaths/GuaZheLingFeng-JiaSha-PV/releases/tag/v4.0.0) · [原曲：卦者灵风《袈裟》／网易云音乐](https://music.163.com/song?id=2021168514)

![袈裟 · 空相：一件红袈裟映在水上](https://github.com/SomeVincentZyuMaths/GuaZheLingFeng-JiaSha-PV/releases/download/v4.0.0/jiasha-v4-cover.jpg)

## B 站投稿

**【gpt-6.2-astra】卦者灵风《袈裟》** · [![在哔哩哔哩观看 PV](https://img.shields.io/badge/Bilibili-%E8%A7%82%E7%9C%8B%20PV-00A1D6?logo=bilibili&logoColor=white)](https://www.bilibili.com/video/BV1kakqzNEYZ)

[![《袈裟》在 B 站的播放页：红袈裟悬在金环前](docs/bilibili-preview.png)](https://www.bilibili.com/video/BV1kakqzNEYZ)

## 渲染技术栈

**Python 负责制作画面，Node.js 负责准备素材。** 画面由本机 GPU 逐帧绘制，FFmpeg 再把画面和音轨合成 MP4。

| 技术 | 在这个 PV 里做什么 |
| --- | --- |
| **Python + NumPy** | 用代码搭出袈裟、金环和禅院，计算镜头的推拉、绕拍和切换。分析原曲的低频能量和起音，让部分镜头和特效随音乐变化。见 [`scene.py`](scripts/scene.py)、[`edit.py`](scripts/edit.py) 和 [`render.py`](scripts/render.py)。 |
| **ModernGL + OpenGL 3.3 + GLSL** | Python 用 ModernGL 调用显卡，GLSL 着色器负责布料形变、光照、阴影、倒影和辉光。着色器源码嵌在 [`shaders.py`](scripts/shaders.py) 等 Python 文件里。 |
| **Pillow** | 把片名、汉字和拼音画成字形图，交给 OpenGL 合成。汉字和拼音共用词轴，唱到哪个词，两行就一起亮金。Pillow 也用来排封面的标题和署名。见 [`v4_captions.py`](scripts/v4_captions.py) 和 [`cover_v4.py`](scripts/cover_v4.py)。 |
| **FFmpeg** | 把渲染帧和音轨输出为 1080p、24 fps 的 H.264/AAC MP4。默认用 NVIDIA NVENC 编视频，也可改用 CPU 上的 `libx264`。 |
| **Node.js（`.mjs`）** | [`download.mjs`](scripts/download.mjs) 从网易云下载音频和歌词，[`netease.mjs`](scripts/netease.mjs) 封装网络请求，[`download_srt.mjs`](scripts/download_srt.mjs) 把逐行歌词转成可单独导入的 SRT。这些脚本不参与渲染。 |
| **uv** | 管理制作时使用的 Python 和依赖；依赖版本记录在 [`requirements.txt`](requirements.txt)。 |

**水里为什么会多一道影？** [`v4_water.py`](scripts/v4_water.py) 用代码生成肩背和毛束；[`render_v4.py`](scripts/render_v4.py) 只在两个指定时段把它交给倒影那一层绘制。主镜头和阴影都不会画到它，所以岸上仍然只有袈裟，水里却短暂映出另一个身影。

GitHub 的 **Languages** 按参与统计的文件字节数计算，不代表渲染耗时。Python 占比高，是因为三维场景、镜头、渲染、字幕合成和内嵌的 GLSL 都在 `.py` 文件中。**SubRip Text** 对应独立的逐行 SRT；成片里的拼音和逐词高亮来自另外的词轴与注音数据。

## 从源码制作 v4

以下命令在项目根目录执行。制作环境为 Windows、Python 3.12（用 `uv` 管理）和桌面 OpenGL 3.3。下载还需要 Node.js 22+、`curl` 和 `ffprobe`；视频编码需要 `ffmpeg`。汉字优先用思源宋体或 Noto Serif SC，亦可回退到系统宋体；拼音用 Cambria。脚本从 Windows 字体目录读取字库。

```powershell
# 1. 下载原曲音频到 music/，逐行歌词到 lyric/
node scripts/download.mjs

# 2. 渲染带逐词高亮和拼音的成片，无需先渲染 v1–v3
uv run --no-project --python 3.12 --with-requirements requirements.txt python -B scripts/render_v4.py

# 3. 单独绘制封面；可以跳过前两步，不需要音频或 MP4
uv run --no-project --python 3.12 --with-requirements requirements.txt python -B scripts/cover_v4.py
```

成片和封面默认写入 `export/v4/`：视频为 1920 × 1080、24 fps，长 2:30.625；封面为 1920 × 1200 的 JPEG。两个入口都支持 `--output`。视频默认用 NVIDIA NVENC；没有该编码器时，在视频命令末尾加 `--encoder x264`。要更换视频的临时目录，可用 `--work` 指向与输出同盘的目录；默认是 `D:\temp\codex\jiasha-pv-v4`。

下载脚本会核对歌曲 ID `2021168514`、歌手、音频时长和网易云返回的校验值，只接受完整音源。v4 词轴另绑定本次制作的 MP3（MD5：`909c4c6b980d9433501ca67a39f4eeb6`），换了音源会提示不匹配，避免字幕悄悄错位。

## 文件在哪

| 要找的内容 | 入口 |
| --- | --- |
| 音频、歌词下载 | [`scripts/download.mjs`](scripts/download.mjs) |
| 下载并导出独立中文字幕 | [`scripts/download_srt.mjs`](scripts/download_srt.mjs)、[导出的 SRT](lyric/卦者灵风%20-%20袈裟.srt) |
| v4 视频、镜头和水中倒影 | [`render_v4.py`](scripts/render_v4.py)、[`v4_water.py`](scripts/v4_water.py) |
| 逐词时间、逐字拼音、字幕绘制 | [`lyric/`](lyric/)、[`v4_captions.py`](scripts/v4_captions.py) |
| B 站封面取景和排字 | [`cover_v4.py`](scripts/cover_v4.py) |
| 旧版镜头、材质和重新校时的方法 | [`scripts/README.md`](scripts/README.md) |

Git 只收录制作代码、依赖清单和编辑过的字幕数据。原始音频、下载的原始歌词、字体、模型和渲染缓存不入库；v4 的 MP4、封面 JPG 和标题 TXT 作为 Release 附件单独备份。

## 下载并导出 SRT

用 Node.js 22+ 和 `curl`，无需下载音频或安装 FFmpeg：

```powershell
node scripts/download_srt.mjs
node scripts/download_srt.mjs --output "export/v4/袈裟.zh-CN.srt"
```

默认导出 UTF-8 的 `lyric/卦者灵风 - 袈裟.srt`，可以单独导入播放器或剪辑软件。字幕使用网易云 LRC 的逐行起点，每句在下一句开始时结束（最多 7 秒），末句停留 3.3 秒。v4 画面里的逐词高亮和拼音仍由各自的字幕数据渲染。SRT 随源码提交，在 GitHub 语言统计中归为 **SubRip Text**。

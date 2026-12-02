# 《袈裟 · 空相》音乐 PV

音乐：卦者灵风《袈裟》（网易云音乐单曲 ID：2021168514）。「空相」是本支独立视觉习作的副题。音乐来自网易云的全长音源，场景、刺绣、镜头和动画均由本目录代码生成。

在项目根目录打开终端：

```powershell
node scripts/download.mjs
uv run --no-project --python 3.12 --with moderngl==5.13.0 --with numpy==2.5.5 --with pillow==13.0.0 python scripts/render.py
```

第一行会把全曲音频保存到 music，把网易云原始时间轴歌词保存到 lyric；会核对歌曲身份、音源校验值和音频时长。第二行渲染 1920×1080、24 fps 的 H.264 MP4，包含立体声 AAC 和可开关的中文歌词。默认使用 NVIDIA NVENC；如没有 NVIDIA 编码器，在命令末尾加 `--encoder x264`，绘图仍需要桌面 OpenGL 3.3。依赖包括 PATH 中的 FFmpeg、ffprobe、curl，中文字库使用本机思源宋体或系统宋体。

各版本的成片分别放在 `export/v1/` 到 `export/v4/`。上面的命令生成 v1。渲染成功并校验后才替换同名成片；可传 `--output "其他路径.mp4"`。临时渲染文件放在 `D:\temp\codex` 下的任务子目录。

## v2：逐词歌词版

歌词采用 Noto Serif SC 可变宋体的 660 字重，1080p 下字身 64 像素；金色与米白使用相同字形，换色时不改变字宽或基线。

```powershell
uv run --no-project --python 3.12 --with moderngl==5.13.0 --with numpy==2.5.5 --with pillow==13.0.0 python -B scripts/render_v2.py
```

默认输出 `export/v2/袈裟 - 空相（v2 逐词歌词版）.mp4`。歌词直接合成在视频画面中，每个词在主唱发音时变成金色并带细金线，随后回到米白色。前奏的曲名由原片头承担。重做 v2 时直接使用 `lyric/卦者灵风 - 袈裟.v2.逐词.json`，不需要下载模型。JSON 中的 `show/hide` 是短句的显示时间，`words[].in/out` 是词的高亮起止时间，单位都是秒。使用同一音源重绘场景，若归档 v1 存在，则原样复制其 AAC 音轨。

如需从音频重新校时：`v2_vocal_reference.py` 用 UVR 的 Voc_FT 分离临时人声，`v2_align.py` 用 SenseVoiceSmall-onnx 同时分析原曲和人声，`v2_timing.py` 对照人声起音、核对重复副歌，并按此曲的语义编排短句。临时模型或声轨不属于成片。模型分别来自 TRvlvr/model_repo 的 `UVR-MDX-NET-Voc_FT.onnx` 及 ModelScope `iic/SenseVoiceSmall-onnx`（model_quant.onnx、tokens.json、am.mvn）。日常改词或微调只需改 JSON 后重新渲染。

- edit.py：32 个镜头的切点、取景、焦距和运动；位置单位为米，转角单位为度。
- scene.py：禅院、袈裟、衣扣、铜秤、药炉、念珠和远景的三维造型。
- art.py：布面金线与鹤纹、铜钱刻字、中文片名与演职员字版。
- shaders.py：布料运动、光照和阴影、倒影、景深和调色。
- render.py：分析音频、驱动镜头、渲染画面、封装音频和逐行字幕。

## v3：妖影版

```powershell
uv run --no-project --python 3.12 --with moderngl==5.13.0 --with numpy==2.5.5 --with pillow==13.0.0 python -B scripts/render_v3.py
```

默认交付 `export/v3/袈裟 - 空相（v3 妖影版）.mp4`，1920×1080、24 fps。歌词、字体和高亮使用 v2 的原始词轴与合成器；优先复用归档 v2 的 AAC 音轨，其次为 v1，两个归档都不存在时才从原曲编码。仍支持 `--encoder x264`、`--output`，以及 `--still-dir <目录> --at 1.167 106.52 107.54 123.77 142.65` 生成指定时间的原尺寸画面。

五处线索依次是 0:01.00–0:01.33 的金边毛尖、1:46.03–1:46.96 的拢襟、1:47.46–1:52.50 的副歌绕肩、2:03.00–2:04.62 的水中侧影、2:14.30–2:23.82 的绕背与空架。出场时间和相机曲线在 `v3_edit.py`；肩背、毛束、手和衣带的三维模型由 `v3_creature.py` 生成。`v3_materials.py` 控制厚布受风、指节压褶、毛发表面以及水面显影。两条旧版入口仍使用各自原来的镜头、材质和输出位置。

## v4：水影版

```powershell
uv run --no-project --python 3.12 --with moderngl==5.13.0 --with numpy==2.5.5 --with pillow==13.0.0 python -B scripts/render_v4.py
```

默认输出 `export/v4/袈裟 - 空相（v4 水影版）.mp4`，1920×1080、24 fps。优先原样复制归档 v3 的 AAC 音轨。支持 `--encoder x264`、`--output` 和 `--still-dir <目录> --at 69.62 123.88 145.75`。

妖影仅在 1:09.283–1:10.083 和 2:03.007–2:04.620 两个湖面镜头。第一处掠过金边，第二处贴近肩背。`v4_water.py` 单独制作一侧肩背和顺向毛束；它只进入水的反射画面，不参与实景、地板反射和投影。袈裟使用 v3 的连续风场，中段回到衣扣，结尾绕到空架。收尾片名分别绘制两个字，用位置留白。

歌词的 74 段、275 个词沿用 v2 词轴；逐字注音保存于 `lyric/卦者灵风 - 袈裟.v4.拼音.tsv`，每个独立乐句一行，每个汉字一个音节，引号不注音。按原曲发音标注「和着」为 hé zhe。汉字使用 64 px Noto Serif SC（660 字重），拼音为 27 px Cambria；两层共用同一个词的高亮区间。修改拼音只需更新表格并重新渲染，无需语音模型。

`cover_v4.py` 单独调用 v4 场景，重新取景并绘制片名字版、印章和原曲署名。无需先下载音频或渲染视频：

```powershell
uv run --no-project --python 3.12 --with-requirements requirements.txt python -B scripts/cover_v4.py
```

默认输出 `export/v4/袈裟 - 空相（v4 封面）.jpg`（1920 × 1200），也可用 `--output` 指定其他文件名。

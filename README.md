# Jianying Batch Drafts · 剪映批量草稿

把一批同名视频和 SRT 转成独立剪映工程。每个工程有一条视频轨和一条可编辑文字轨。可调字号和纵向位置。支持桌面界面和命令行。

**预览版**　已用 Windows、Python 3.12、pyJianYingDraft 0.3.1 测试生成与回读。尚未在剪映客户端验证显示、导入或导出。不同版本的草稿格式和发现机制可能不同。先用一对样片试用，勿直接写入正式工程库。

## 快速开始

安装 Python 3.10+（桌面界面需要 Tkinter）。下载并解压源码，在该目录打开 Windows 终端。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe desktop.py
```

安装完成后也可双击 **Start-Windows.cmd**。准备素材目录和另一个空的输出目录。示例目录结构如下。

```text
input/
  interview.mp4
  interview.srt
  intro.mov
  intro.srt
output/
```

1. 选择两个目录。仅处理顶层的 MP4、MOV、MKV 和 UTF-8 SRT，支持 BOM。每组只允许一个视频和一个字幕文件。
2. 点「仅检查」。若有重叠、乱序、缺少配对、时间越界或目标已存在，先修正再运行。可用 [SRT Tidy](https://github.com/glassgrass-art/srt-tidy) 整理字幕，导出后把文件名改成与视频同名，只保留一份 SRT。
3. 设定字号和垂直位置，点「生成」。每份草稿位于输出目录的 `JY-文件名` 文件夹。默认 30 fps，画布沿用素材报告的宽高。
4. 退出剪映并备份草稿库。在测试环境把一个完整的 JY 文件夹复制到剪映设置显示的草稿目录。不要覆盖同名工程。重启剪映，检查识别、音画同步和文字位置。若未识别，请保留原库并记录客户端版本，工具不会改写草稿索引。

**隐私**　草稿引用源视频的绝对路径，也包含字幕全文。不要移动素材或公开上传生成的 JSON、字幕、截图和日志。程序不上传素材。安装依赖需要网络。

## English

Generate one new Jianying desktop draft per matching video/SRT pair, with editable text segments. Select two existing folders. Use **Check** before **Build**. The CLI can also run in a virtual environment with the pinned dependency installed.

```sh
python drafts.py input output --check
python drafts.py input output --size 8 --y -0.7
```

The batch validates every pair, stages generated files, reloads each draft and refuses to overwrite destination folders. A disk error during final copying may leave a partial batch. Check the output directory before retrying. Keep the source videos in place. Generated files contain local paths and caption text.

This preview targets the JSON format written by [pyJianYingDraft](https://github.com/GuanYixuan/pyJianYingDraft). It does not modify existing drafts, register entries in the editor database, decrypt projects, recognize speech or export MP4. Text is plain, without SRT styling interpretation. Test one draft in an isolated library first. Editor compatibility, rotation metadata and rendering are unverified. This is an independent project.

## Tests

Install FFmpeg with libx264 for synthetic test media, then run `python -m unittest -v`. Tests cover portrait and landscape clips, Unicode, BOM, track timing, distinct IDs, existing outputs, validation and staging cleanup. No personal footage is needed.

MIT for this repository's code. Dependencies are installed separately. For bug reports, include tool versions and synthetic reproduction steps only.

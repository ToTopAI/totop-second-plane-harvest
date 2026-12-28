# 第二架 Ⅱ · 丰收

**The Other Plane II · Harvest**　 /　26 秒　 /　720 × 1280　 /　24 fps　 /　双声道

隔着舷窗，乘客在拍一架停在半空的红尾客机。镜头沿着蛛丝退回，才看清另一端已经缠住了自己的机翼。

[观看 V02 原片](https://github.com/ToTopAI/totop-second-plane-harvest/releases/download/v2.0.0/Harvest-V02-Master.mp4)　·　[下载全部制作资产](https://github.com/ToTopAI/totop-second-plane-harvest/releases/tag/v2.0.0)　·　[第一部《第二架》](https://github.com/ToTopAI/totop-second-plane)

<p align="center"><img width="31%" src="stills/window.jpg" alt="机翼与红尾客机"> <img width="31%" src="stills/spider.jpg" alt="上方巨蛛收丝"> <img width="31%" src="stills/nest.jpg" alt="巢内的客机与蛛群"></p>

影片以 Blender 三维建模、关节动画和 Cycles 渲染完成。主蛛换足时，旧网结回弹，新落点下沉。另一只前爪收紧的丝牵动两架飞机。所有镜头及声效在本地制作，未使用视频生成模型。

## 影片和模型

| 文件 | 内容 |
| --- | --- |
| [V02 有声原片](https://github.com/ToTopAI/totop-second-plane-harvest/releases/download/v2.0.0/Harvest-V02-Master.mp4) | 26 秒，624 帧，H.264 High，BT.709，双声道 AAC |
| [翼尖到蛛巢](https://github.com/ToTopAI/totop-second-plane-harvest/releases/download/v2.0.0/Harvest-V02-Excerpt.mp4) | 13.5 秒修订片段，从挂丝到舷窗被封 |
| [巨蛛换足双屏对照](https://github.com/ToTopAI/totop-second-plane-harvest/releases/download/v2.0.0/Harvest-V02-Motion-Compare.mp4) | 左侧 V01，右侧 V02。原速后接半速重放，静音 |
| [翼尖挂丝与第一次落爪](https://github.com/ToTopAI/totop-second-plane-harvest/releases/download/v2.0.0/Harvest-V02-Wingtip.mp4) | 近处的机翼如何牵动上方巨蛛 |
| [V01 有声原片](https://github.com/ToTopAI/totop-second-plane-harvest/releases/download/v2.0.0/Harvest-V01-Master.mp4) | 修改动作和蛛丝之前的版本 |
| [捕网蛛 V12.1](https://github.com/ToTopAI/totop-second-plane-harvest/releases/download/v2.0.0/Harvest-Spider-v12.1.blend) | 最终使用的 Blender 模型，含足节校正 |

## 从分镜到成片

- [第十一稿剧本和 12 张分镜](project/第十一稿_窗顶的巨蛛/第二架_丰收_第十一稿_窗顶的巨蛛.md) · [早期概念图与参考帧](https://github.com/ToTopAI/totop-second-plane-harvest/releases/download/v2.0.0/Harvest-Concepts-01.zip)
- [捕网蛛造型与环视](project/巨蛛造型_v12/读我.md) · [生成模型的脚本](project/巨蛛造型_v12/make_spider.py) · [单足动作测试](project/巨蛛造型_v12/足节校正_v12.1/单足测试)
- [V01 制作记录](project/丰收_样片_v01/制作记录.md) · [V02 制作记录](project/丰收_样片_v02/制作记录.md) · [两版同帧对照](project/丰收_样片_v02/review/final/同帧对照.jpg)
- [镜头脚本](project/丰收_样片_v02/脚本) · [渲染分段](project/丰收_样片_v02/units.json) · [声音设计](project/丰收_样片_v02/脚本/soundstage.py) · [立体声 WAV](project/丰收_样片_v02/work/audio/soundtrack_source.wav)
- [原始素材清单及软件版本](project/丰收_样片_v02/review/sources/asset-index.json) · [逐帧数据](project/丰收_样片_v02/review/final/frame_metrics.csv) · [画面总览](project/丰收_样片_v02/review/final/contact.jpg)

## 恢复工程

[完整归档](https://github.com/ToTopAI/totop-second-plane-harvest/releases/tag/v2.0.0)收录 6,255 个原始文件，共 7,282,066,878 字节。Git 里的 `project/` 方便直接查阅脚本和图片。部分文档链接已指向下载地址。归档保留原文件内容和相对路径，包含三份 Blender 工程、两版样片、旧备份、无损中间片、帧序列、缓存、测试、日志和工具。GitHub 的 **Code → Download ZIP** 只含浏览用的仓库文件。

### 只需看片或继续剪辑

[restore.py](restore.py) 和 [archive.json](archive.json) 要放在同一目录。脚本使用 Python 3.10 或更新版本的标准库，全程离线，只写入新目录。运行 `python restore.py --preset edit --list` 可以列出恢复剪辑所需的下载文件。

| 选择 | 下载量约 | 恢复内容 |
| --- | --- | --- |
| `model` | 62 MB | 单独的 V12.1 模型 |
| `player` | 213 MB | V02 原片、逐帧看片页、双屏对照与缩略图 |
| `edit` | 811 MB | 看片素材、无损画面、WAV、调色与编码参数 |
| `full` | 7.04 GB | 完整目录树，解包后约 7.28 GB |

例如，在装有 GitHub CLI 的 PowerShell 中，进入本仓库根目录后按需取回剪辑素材。

~~~powershell
$repo = 'ToTopAI/totop-second-plane-harvest'
$files = python ./restore.py --preset edit --list
foreach ($file in $files) {
    gh release download v2.0.0 --repo $repo --dir ./assets --pattern $file --skip-existing
    if ($LASTEXITCODE -ne 0) { throw "Download failed for $file" }
}
python ./restore.py --preset edit --archives ./assets --out ./Harvest-Edit
~~~

### 完整恢复

在新目录中运行以下两行即可取回全部制作文件。下载与解包同时占用约 14.4 GB，建议预留 16 GB。

~~~powershell
gh release download v2.0.0 --repo ToTopAI/totop-second-plane-harvest --dir ./assets
python ./assets/restore.py --archives ./assets --out ./Harvest
~~~

脚本先核对下载文件的 SHA-256，再逐个解包并拼接三段 MKV 的分卷，同时校验所有恢复文件。要单独检查本地归档，可将 `--out ./Harvest` 换成 `--check-only`。[SHA256SUMS.txt](SHA256SUMS.txt) 也可用于独立核对。

- `动画片/巨物目击/第二架_收网/丰收_样片_v02/逐帧看片.html` 打开后可循环看关键动作。
- `动画片/巨物目击/第二架_收网/丰收_样片_v02/work/online.mkv` 和 `work/audio/soundtrack_source.wav` 分别是无损画面和独立声轨。
- `AIAssets/巨物目击/01_云层之上的蛛网/` 内有六批概念图与参考帧。

## 制作环境

渲染使用 Blender 5.2 LTS 与 Cycles，合成使用 Python 3.12、FFmpeg 7.1。V02 重拍第 150 至 483 帧，首尾沿用 V01 素材。完整复现需保留两个版本、V12.1 模型和原有目录关系。各镜头构建入口为 [build.ps1](project/丰收_样片_v02/脚本/build.ps1)，选用的分段列在素材清单的 `selected_units` 中。

部分历史文档和日志含制作机器上的绝对路径。早期参考片见[《第二架》](https://github.com/ToTopAI/totop-second-plane)和[《过云》](https://github.com/ToTopAI/totop-between-decks)。`online.py` 调用的本机工具通过 `VIDEO_WORKBENCH` 指定，系统软件和外部工作台需另行配置。直接剪辑已保存的画面与声音无需启动 Blender，编码参数见 [render-plan.json](project/丰收_样片_v02/render-plan.json) 和 [finish.ffgraph](project/丰收_样片_v02/filtergraphs/finish.ffgraph)。

[随工程保存的第三方工具说明](third-party/README.md)

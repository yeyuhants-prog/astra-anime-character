# Astra 的运行约定

## 开始当前任务

先读[参考图与对话](reference.md)，区分造型依据和环境自检。当前用户提供的角色与选择是唯一项目上下文。不要假设存在历史工程、任何特定的文件名、插件、网盘、资产库、工作站或可用 GPU。临时文件只放入此次任务的独立工作目录，保留原始输入。不要要求用户自己运行下面的命令。

1. 定位当前已加载的 `SKILL.md`，由其父目录解析 `scripts/` 与 `references/`。不要拿当前项目目录冒充技能目录。若只拿到一份入口文件，需完整技能目录。Git 克隆或发行 ZIP 均可用，包内没有展示模型和商业素材。
2. 查找真实可执行文件，先用 `--version` 核对版本。优先用已有安装、环境路径和获准工具。Windows 检查 PATH、用户明确给出的路径、常见安装目录。macOS 可落到应用包的 MacOS 目录。Linux 注意独立解压版的实际位置。不要猜盘符。用 Blender 的 Python 执行含 `bpy` 的脚本。
3. 实测基准为 Windows Blender 5.2.5 LTS、内置 Python 和 NumPy。自检使用完整带 Cycles 的桌面版后台运行，PNG 排图还需要 `ImBuf.with_buffer`。其他版本先用独立样本核实所需功能。HTML 对照另支持 Python 3.9 及以上。现有项目能直接读写时不必重复自检。
4. 当前任务允许时，用编辑器或 MCP 查询未保存场景。先复制或另存，保留用户现场。无 MCP 可在后台直接操作磁盘副本。含可信工程专用脚本的成品在禁用自动执行时可能不会完整求值，显式报告差异，勿擅自降低用户的全局安全设置。

## 由你执行的环境检查

下面的命令以技能根为起点。实际调用可直接将 `S` 设成已定位的绝对路径，`B` 为应用程序路径，`W` 为任意可写工作区。新建输出名，重复运行换目录。输出位置与技能源、用户原件分开。

### Windows PowerShell

优先从 PATH 定位。未找到时把备用路径改为实际安装的 [blender.exe](https://docs.blender.org/manual/en/latest/advanced/command_line/launch/windows.html)，保留引号。

```powershell
$S = (Get-Location).Path
$W = $HOME
$B = Get-Command blender -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source
if (-not $B) { $B = Join-Path $env:ProgramFiles 'Blender Foundation\Blender 5.2\blender.exe' }
if (-not (Test-Path -LiteralPath $B -PathType Leaf)) { throw '请把 $B 设成实际的 blender.exe 路径' }
if (-not (Test-Path -LiteralPath "$S/scripts/selftest.py")) { throw '请进入含 SKILL.md 的目录' }
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/selftest.py" -- --out "$W/AstraCheck_v01"
if ($LASTEXITCODE -ne 0) { throw '自检失败，请查看终端输出和报告' }
```

### macOS 或 Linux 的 Bash、Zsh

macOS 备用路径指向[应用包内部的程序](https://docs.blender.org/manual/en/latest/advanced/command_line/launch/macos.html)。Linux 若用独立解压版，请把下面的 `B=...` 行改为解压目录中程序的绝对路径，例如 `B="/opt/blender/blender"`。

```bash
S="$PWD"
W="$HOME"
B="$(command -v blender || true)"
if [ -z "$B" ] && [ "$(uname -s)" = Darwin ]; then
  B="/Applications/Blender.app/Contents/MacOS/Blender"
fi
(
  set -eu
  [ -x "$B" ] || { echo '请设置 B 为 Blender 程序的绝对路径' >&2; exit 1; }
  [ -f "$S/scripts/selftest.py" ] || { echo '请进入含 SKILL.md 的目录' >&2; exit 1; }
  "$B" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/selftest.py" -- --out "$W/AstraCheck_v01"
)
```

检查退出码与输出目录里的 `report.json`。运行成功应为 `status = passed`。有 `failed` 时看 `error` 与相应的 `.log`。若没生成报告，先查终端报错、所选程序、脚本位置、输出路径是否已存在和写权限。正常应有 `study.blend`、`head.blend`、`audit.json`、`sections.json`、`sections.svg` 与 `preview/01_front.png`。没有可用渲染环境时，在自检命令的输出路径后追加 `--no-render`。仍需带 Cycles 的 Blender，报告的 `steps.render` 会标为 `skipped`。只有 `steps.render = passed` 才表示实际出了预览。自检只验证内置练习链路，真实工程的外链、绑定和造型另验。

## 按手头条件选择工作

| 现有条件 | 可以继续做什么 |
|---|---|
| 只有 Blender 和本包 | 离线自检、起稿、头模试形、截面、复拍和抽检。无 MCP 时直接用后台进程读已保存的工程副本。未保存的界面状态需先另存或借助获准的现场工具 |
| 已有角色工程 | 直接用提供的文件、材质、依赖和目标帧精修。缺外链先查打包及相对路径，说明哪些效果尚不能复现 |
| 新建角色，无法联网或生图 | 先选定二维原画。优先用已提供的同造型多视图，缺关键视角就索取原设或经确认的补图。缺图期间可整理可见比例和试验工具，不拿练习头或自建模型反推原画 |
| 无读图或视频理解工具 | 可核对工程结构和输出，保留原尺寸图供人工检查。可在本地播放视频或解码为连续帧。FFmpeg、ffprobe 仅用于相应的视频检查。没看过的画面、节奏和音画同步明确标为未验 |
| 无 Blender 或无运行权限 | 可看已给的参考图、分析脚本、准备修改步骤，不能声称已改工程或通过实拍 |

生图、联网、MCP 和视频工具均按实际可用性与授权选择。技能不会授予额外权限。离线或私有素材留在获准环境，不为补齐工具而擅自上传。

## 需要验证多视角流程时

首次接入新渲染环境、排查转面或验证代码改动时，可在上面的 `--out` 路径后添加 `--turns`，不能同时使用 `--no-render`。读取 `report.json` 中的 `steps.turns`，再用原生视觉**实际打开** `turns.png`。技术自检只说明脚本与机位链路跑通，不能决定造型取舍。

- `probe.blend` 使用脚本生成的独立头模，帧 1–5 分别为 A–E 的离散试形。每行只考察一项变化，四列为正面、35°、45°、严格侧面。读取 `views_A/camera.json` 和其余各行，同一列使用相同变换、画幅、曝光、灯、采样及材质。颜色或朝向有意改变另行标明。
- 按[实际案例第 3 节](decisions.md)解释现象。不要选了看起来最好的一行就停。指出改对的区域、仍然失败的角度、哪一行能排除“只是回宽就好了”的假设。模型应从当前任务原画重建，绝不将测试头冒充用户角色或用于生成设计参考。
- 此测试仅作用于程序生成的默认头模。`face_probe.py` 中的区域坐标、遮罩和幅度都是专用反例，禁止直接应用到用户网格。真实项目在自身头部局部坐标和稳定解剖锚点下重建遮罩。

## 先整理证据

- 一张图先提取剪影、色块、三处识别点和一处不对称。沿人物中线标颅顶、下巴、肩、肘、腕、胯、膝、踝、鞋底。以头高归一化，缺腿的图不外推腿长。侧深未知就做两个侧面小样，标注推定值。
- 多张图先按视角、镜头和服装分组。近距离广角里的大手、俯视的短腿、刘海外沿和角尖均不适合做解剖尺度。动作参考取准备、发力、到位、回落，保留原帧号和帧率。
- 已有工程先盘点对象、模型单位、父级、形态键、驱动器、动作槽、绑定空间、缓存和外链。复制整个依赖目录或用 Blender 另存并检查相对路径，不能只复制一个带外链的文件。可用 Blender MCP 读当前会话、查选区和机位。批处理用独立后台进程，避免重置当前窗口。
- 正式项目可在技能包外另建 `source/`、`work/`、`proof/`、`release/`。用 `v01_scale`、`v02_face` 这样的名字，旁边记一行“基于哪个版本、这次动什么、验证了什么”。公开分享剔除私人截图和未经许可的第三方资产。

## 从空场景跑通

需要程序化起稿时，沿用上面的 `B`、`S`、`W`，用另一个新目录 `O` 自定义比例稿。按顺序执行，`--` 之后是脚本参数。示例仅验证构造链路。真实角色以已确认资料和专属构造器定形。下面用原灯光的 `beauty` 模式拍小图，关闭图形界面的环境也可先试 Cycles。只做建模时可跳过复拍。

```powershell
$O = Join-Path $W 'AstraStudy_v01'
New-Item -ItemType Directory -Path $O -ErrorAction Stop | Out-Null
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/start.py" -- --out "$O/study.blend" --height 1.64 --heads 6.8 --style academy --hair bob --accent 238681
if ($LASTEXITCODE -ne 0) { throw '起稿失败，请检查上面的报错' }
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$O/study.blend" -P "$S/scripts/proof.py" -- --collection Character --views front,three,side,back --mode beauty --samples 4 --size 384 --out "$O/body"
```

```bash
O="$W/AstraStudy_v01"
(
  set -eu
  mkdir "$O"
  "$B" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/start.py" -- --out "$O/study.blend" --height 1.64 --heads 6.8 --style academy --hair bob --accent 238681
  "$B" -b --factory-startup --disable-autoexec --python-exit-code 1 "$O/study.blend" -P "$S/scripts/proof.py" -- --collection Character --views front,three,side,back --mode beauty --samples 4 --size 384 --out "$O/body"
)
```

确认 `body/` 有四张 PNG 和 `camera.json`。其余参考中的 PowerShell 示例用同一组变量。Bash 或 Zsh 把每行开头的 `& $B` 换成 `"$B"`，路径保留引号，目录赋值用 `H="$W/AstraHead_v01"` 等写法。检查退出码，失败先读终端错误。重跑换新输出，保留上一版。

- `--height` 是鞋底到颅顶的米数，`--heads` 是这段长度除以头高。可试 `5.5–9`，极端比例需跟着重做衣领、辫根和袖口。`--style porcelain` 换长裙风格，`--hair bob|long|off` 选其一，`--accent` 为六位 sRGB 色值。使用新文件名重建，不会覆盖手工精修。
- 正面朝 −Y，+Z 向上，+X 是人物左侧。`Character` 下分别有形体、头脸、发、衣、饰品。`Guides/Landmarks` 是 16 根非变形标尺骨，默认隐藏。检查时只在工作副本显示该集合并启用叠加。`Studio` 保留相机和灯光。
- **第一关**　从新进程重开，确认靴底落地、侧面头颈相接、正面五指能读出。需去发复拍时把上条复拍命令中 `--collection Character` 换为 `--focus Head --hide "03 Hair"`，另存至 `"$O/head"`，核对眼口仍在脸上。接下来读 [头模实作](head-lab.md) 和 [比例与头脸](face.md) 修轮廓，做实际角色的专属表面、发束、衣装。要动起来时再读 [拓扑与全身绑定](body.md)，把分段壳体重做为连续的动画网格。

## 让参数可改

给每截体块写出中心、半宽、半深、截面朝向。在空场景建头部剖面列，依高度插值。每圈按相同起点和顺序采样 `(cx + rx·sin θ, cy − ry·cos θ, z)`，相邻截面连四边面，最后一列回接第一列。肢体用骨段方向的局部平面，沿中心线平行传递截面朝向以防突然翻转。建模时保持网格生成顺序稳定。

改身高先更新关节中心和截面，再按局部坐标重挂衣物、发饰、眼睛和鞋。形态键建成后保住顶点顺序。确需改拓扑先开新基网，显式转移权重、UV 与修形，逐项对照后再替换。

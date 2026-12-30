# 验证与交付

先按[起步](start.md)完成「从空场景跑通」，沿用 Blender 程序 `$B`、技能目录 `$S` 和练习目录 `$O`。这里的 `study.blend` 是起稿输出。`gesture.blend`、`hero.blend`、`master.mp4` 及其对象名是占位示例，包内不提供，需替换为自己的文件和实际名称。输出用新名字，检查退出码与日志，再读图和 JSON。

## 先选验收范围

**用户只要多角度、多帧看图**时，直接交少量辨别力强的同位图。下面的量化、批量扫描、网页、视频和整套交付流程按实际需求选用。不要把抽帧目检写成全片通过。

1. **认准画面。** 从原工程复现截图，核对场景、高模或预演、动作与帧、角色左右、镜头、裁切和开关。拼图局部先找回对应行列和修前修后，避免把栏线当成模型边缘。匹配不了就标明近似。
2. **分两次看。** 固定同一姿势转相机，先看标注角和相邻小偏角，再补能暴露深度的正、侧、斜背或另一侧。固定机位换动作，看自然位、进入、峰值和退出，问题来得快就补前后连续帧。镜头转角不等于关节活动范围。另用一项未参与调整的动作或反侧姿势查回归。
3. **给局部留参照。** 肩部留双肩、锁骨和肘，腕掌留半条前臂与指尖，膝部留腰胯和落脚。修前修后同姿、同光、同尺，保留清楚的版本或开关、动作名和帧号。看[着色与穿戴](look.md)时再回到原材质和全身，同一帧不要借换灯或换相机改善轮廓。
4. **从定稿取图。** 推算网格和离线样张适合筛方向。交付比较用实际版本在 Blender 求值，别混进中间候选的画面。高模和预演分别确认修改器次序、细分、显隐、驱动与网格对应。只验一层时标明另一层未测。

## 一　同机位实拍

```powershell
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$O/study.blend" -P "$S/scripts/proof.py" -- --focus Head --only '02 Head' --mode clay --views front,turn45,side,low,turn60,high3 --size 768 --out "$O/face_A"
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$O/study.blend" -P "$S/scripts/proof.py" -- --match "$O/face_A/camera.json" --mode beauty --samples 12 --out "$O/face_light"
```

首行验证灰模，第二行看同一模型的灯光材质。比较改模前后时，把第二行的输入换成改版文件，保持 `--mode clay` 不变。直接读各目录的原尺寸 PNG，有浏览器时也可打开 `index.html` 总览。优先检查头顶、眼角、下巴、后脑和颈根。发现色斑或鼓包时按[分层受光检查](look.md)复拍。

| 参数 | 作用 |
|---|---|
| `--focus Head` 或 `--collection Character` | 按单对象或集合包围盒取景。二选一。别的可见对象仍会入镜。默认按全场可见几何。 |
| `--only Skull --only Eyes`、`--hide "03 Hair"` | 白名单与排除集合，可重复。只保留指定几何仍保留灯。已禁渲染的对象、外部实例及视图层排除项须另查。 |
| `--views` | 正面为 −Y。可用 front、light3、three、far、turn15、turn30、turn35、other35、turn45、other45、turn60、turn65、turn75、side、other、rear3、back、high、low、high3、low3。列表用英文逗号且不加空格。要精确复现其他角度时用工程相机或独立副本设角，别将相近预设标成指定角度。 |
| `--mode` | clay 是同色灰模，material 是 Workbench 材质色，beauty 保留原引擎和材质。前两种不能证明节点材质正确，且需要可用的 Workbench 图形环境。不可用时用 `beauty` 在支持的渲染器上复拍，灰模可另存中性材质副本。脚本关闭合成和视频序列，最终效果还要在真实成品机位复拍。 |
| `--size`、`--margin`、`--frame` | 方图边长、包围盒倍率、求值帧。默认 640、1.18 和当前帧。斜角被切就扩大边界。 |
| `--match` | 读取前一组 camera.json，锁定中心、视角、比例、分辨率，继承帧号和显隐列表。不能同时指定取景对象、视角、倍率或分辨率。可用 `--frame` 改帧。需另行保持灯光、材质和姿势不变。 |

### 可选的本地比较页

用 `--match` 生成第二版之后可运行 `compare.py`。默认比较两至八份同机位记录。网页支持选择角度、并排、滑动分界和原尺寸查看。用 `--embed` 嵌入 PNG，可单独拷走。省略时采用相对路径，连同复拍目录一起移动。相机、正交跨度、画幅或单位不一致时，先重新复拍。以下示例专门比较灰模和成色，所以明确使用 `--allow-look`。无浏览器或只需图片时跳过本节。比较几何改动时保持同光同材质，去掉该选项。

```powershell
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/compare.py" -- --take "灰模" "$O/face_A" --take "成色" "$O/face_light" --allow-look --out "$O/compare.html" --embed
```

网页检查的是相机矩阵、正交跨度等已记录的量。被摄物移动、灯光节点、环境贴图、局部材质、几何可见性和遮挡仍需读图。分别回读原帧，别把网页加载成功当作美术通过。

### 优先交同机位 PNG

让 Astra 看图时优先用 `proof.py --images-only` 生成 PNG 和机位记录，再用 `compare.py` 直接排图。下例假定你已用上面的命令准备好一个裸头基线，并另存改动后的 `study_B.blend`，两者网格名称一致。按当前工程替换路径和对象。跨动作请检查各版实际动作与骨架槽，不能只信相同帧号。

```powershell
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$O/study_B.blend" -P "$S/scripts/proof.py" -- --match "$O/face_A/camera.json" --images-only --out "$O/face_B"
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/compare.py" -- --take A "$O/face_A" --take B "$O/face_B" --out "$O/turns.png"
```

- 同帧 A/B 不加放宽开关。对照进入、峰值、退出时，逐次调用 `proof.py --match … --frame 帧号`，每次写新目录。给 `compare.py` 增加 `--allow-frame` 仅放行帧号。若灯光或可见性也变，先找原因。`--allow-look` 仅用于刻意改变分色、光照等的诊断，并说明差异。
- 正面为 −Y。`three` 是 38°，不能冒充 35°。需要近斜侧用 `turn35`，反侧用 `other35`。正负角从场景轴定义，先看左右耳饰确认。主体移动可能出框，先用能容纳所有姿势的机位再拍全组。只比手腕时可在工程副本中给同一骨段建立跟随局部系，显式标记已对齐的轴。
- PNG 需要 Blender 5.2 的 ImBuf 接口。按输入顺序每个版本一行，每个机位一列，写入 8 位原始像素。若没有这个接口，直接读取并列展示源 PNG。分辨率很大时拆成几组。合图只用于选角，疑点回原尺寸复核。
- 保存后另起进程读成品。固定原机位、画幅、动作和光线验证，不再次注入尚未保存的临时代码。角度对得上也要核对瞳线、脚底、姿势和镜头裁切。

## 二　数据与动作

```powershell
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$O/study.blend" -P "$S/scripts/audit.py" -- --mesh Head --mesh Palm.L --self --rig Landmarks --wrist Forearm.L --bones Hand.L --out "$O/study_check.json"
```

这是单帧样例，`Landmarks` 仅作比例标尺。下面换成已装配、已蒙皮的实际工程。先枚举骨架和物体名。三维曲线可用作接触对象，但须能转成有面的网格。`--weights` 只收网格。

```powershell
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$O/gesture.blend" -P "$S/scripts/audit.py" -- --frames 1,20,37:45,48:80:4 --mesh HandSurface.L --self --pair HandSurface.L Sleeve.L --rig Armature --wrist Hand.L --bones Thumb.01.L,Thumb.02.L,Thumb.03.L --weights --strict --out "$O/action_check.json"
```

- 帧段首尾包含，按步长采样。首帧应是明确的参考姿态。记录帧率、单位和渲染开关。脚本按当前视图层的依赖图求值。渲染细分和可见性另测。`--strict` 在写完报告后因警告返回失败，便于批处理。只检查外链时可不指定网格。记录未打包的序列与 UDIM，手查全套文件和缓存。单位 NONE 时报告暂按 1 Blender 单位为 1 米。
- `frames[].meshes` 记录顶点、面数、四边面、边界、松散边、多面共边、近零面积面和世界尺寸。边界可以是有意留出的衣口。不可把报告中的面数当作可导出的三角数。`weights` 检查原始顶点组中匹配变形骨的非零权重总和、首批异常顶点和最大影响数。遮罩、包络、自动归一、修改器次序与平台截断需另查。
- `bones` 以手腕为参照，读取求值后的骨段首尾、长度、相对首帧的位移和方向差，以及相对上一**采样帧**的方向差。能排除整体刚体转动，看不见沿骨段的纯扭转。要测关节屈曲，取父骨逆矩阵乘子骨矩阵，消掉静止偏置，在目标局部轴上拆出摆动和扭转。先看 [手部](hands.md)。
- `contacts` 中的面编号属于当帧求值网格。`--pair` 查指定两物体，`--self` 只查明确列出的 `--mesh` 并忽略共顶点面。BVH 提供候选，包裹、恰好共面、接近但未碰、帧间穿越、只有线没有面的对象都可能漏掉。实测对齐的两个方块有重叠而共面时也会零报告。复核相邻帧、厚度和剖面，必要时做双向采样、距离和包围体测试。对同一条链的多个对象需逐个指定，不能拿一个链环的结果代表整条链。
- 先查开手、捏合、握拳、比心的准备与到位，再测过渡，左右手异步也要试。对闭眼、开口、肩髋、大跨度衣袖、翼根和尾尖分别保留最差帧。发现错误先局部试，回到全身看有没有新问题。

## 三　交付前重开

**给多场景工程做一次反例测试。** 在独立进程中，直接用 `scene.copy()` 得到、尚无任何使用者的副本，当前会话能渲染，重新打开时可能已经丢失。对白模三联、产品展示、备选灯光等要保留的副本，创建后设置 `variant.use_fake_user = True` 或确保有真实使用者。检查每个场景的活动相机、分辨率、目标集合和实例来源。想共享的头网格应指向同一个数据块。

先把预期写下来。用实际工程名替换以下示例。故意把其中一个场景名改错，先确认检查会报告 `scene_missing` 并返回非零，再恢复正确期望，用新的报告名重跑。

```powershell
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$O/hero.blend" -P "$S/scripts/audit.py" -- --out "$O/重开.json" --expect-scene "造型" body_front --expect-scene "日景" pavilion --expect-scene "月景" lotus_night --expect-collection "独立折扇" off --mesh Head --self --strict
```

`--expect-scene` 可重复，第二个参数写 `-` 可接受任意有效场景相机。`--expect-collection` 检查已连接的非空集合及其监视器、相机开关。父级、视图层排除、对象遮挡和相机取景仍需实拍确认。关闭原进程后，从磁盘载入每套场景各出一张图，再在另一个角度验证配件能随父级整体移动。


1. 新进程打开交付目录的工程，确认相机、活动场景、单位、集合开关、局部轴、可见效果、贴图和依赖。临时换路径复拍。默认禁用脚本自动运行，有依赖的驱动、插件或模拟要写明并验证。可隐藏的配件至少各拍一次开和关。
2. 静态至少留全身正侧背、去发头或脸部白模、三分之四肖像、服装与手足近景。核对地面和背面遮挡。移动一件附属品后其徽扣、吊坠和描线应一起走。出示一组舍弃方案与取舍原因。不要把用户当成第一轮质检。
3. 动画额外留无特效原速动作、局部骨架与蒙皮同步对照、关键帧和问题帧、求值范围和检查记录。交 GLB/FBX 时新建空工程回导，比较姿势、单位、朝向、骨架、材质、形态键与抽样帧。原生节点、曲线和驱动通常要专门转制。
4. 交视频时先看成片和音画，再查技术参数。检查片尾、循环接点、单帧闪烁和抽帧节奏。以下可选命令需另有可执行的 ffprobe 和 ffmpeg。未安装时用现有解码工具或播放器检查，标明未测项。

```powershell
ffprobe -v error -count_frames -show_entries stream=index,codec_name,width,height,avg_frame_rate,nb_read_frames,sample_rate,channels:format=duration -of json "$O/master.mp4"
ffmpeg -v error -xerror -i "$O/master.mp4" -map 0:v:0 -map "0:a?" -f null -
```

5. 一页交接表写清选用的原图与许可范围、实际版本、运行方式、如何切换道具与镜头、检查的文件和帧、已知限制。明确区分「原画」「生成推演」「三维实拍」「合成后结果」。打包时去掉临时缓存、个人绝对路径、无权再分发的资料，解压到新目录重测核心步骤。

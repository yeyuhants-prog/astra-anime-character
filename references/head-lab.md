# 无发头雕试形

新建高精角色时先确认原画并核对各视角，再把方向做成立体网格。只想离线试用脚本，可直接从下文的「在 Blender 里做一组可比的头」开始，用包内参数做练习。单张立绘没有足够信息唯一确定后脑、眼窝和耳位，要明说取舍。

## 先选一个方向

1. 回到用户点名的造型。从已有资料或获准的公开来源确认作者、完整大图与设定页。看全图，再按原尺寸看脸。优先选择轮廓清楚、眼眶高度和口角可分、未被二次滤镜改变的版本。若只是同一线稿更高分辨率，记录替换理由即可。换作者、造型、年龄感或表情基准时先让用户选。
2. 已有获准的头部设计稿就直接比较。需要补图且生图可用时，以该**二维原图**为输入，独立生成无发头雕研究。先检查眼位跨视图是否一致，再比较神态。每次从同一原画出发，固定朝向、构图和照明。一次写一个方向，避免在同页画出不同人。示例指令如下。

> 只以随附角色原画为身份依据。保留〔眼形、眉眼节奏、脸长、气质〕，把歪头扶正。做一张横向灰底亚光瓷泥头雕研究，同一颗头从左到右为正面、向画面左转约 40°、向左纯侧。头顶完整、颈部平切，去掉发型、帽饰、耳坠和衣领。三颗头同尺度同瞳高，平视长焦，鼻底、耳根与下巴高度对齐。眉睫和虹膜用浅深灰度保留辨识，从侧上方照明。保持〔当前角色的嘴型〕，不另加夸张表情。去除文字、界面和花边。

- A 保持插画比例，暗部简练。看缩略图有没有角色味。
- B 增加眼眶深度和颅面真实体积。检查鼻基底、耳位、颈根，同时防止年龄感漂移。
- C 保留插画眼神，在侧面和三分之四角度补出颞部、上睑厚度、颊面到颏点的转折。适合需要兼顾多视角的游戏美术。
- 先遮发饰再认角色，最后想象加回发型会露出哪里。选最重要角度成立、其他角度容易修复的一套。记一行「选谁、留下什么、哪里仍需推断」。生成的三颗头若长得不同，按视图记各自可用部分。杜绝把互相矛盾的边缘平均成一张新脸。

## 由影像落到三维

- 先区分平视、俯仰、头部侧倾和透视。以双瞳连线校正画面倾斜，检查鼻底、耳点有没有明显俯仰。以颅顶到颏底为 H，正面中线为 0。眼睛、下巴可见就量真实像素，刘海下的发际和头骨各记为推测。斜侧不要拿作正投影量宽。
- 同尺度对齐纯正与纯侧的眉弓、瞳线、鼻底、唇线、颏底。每隔 3% 至 5% H 采一行，在颅顶、眼下和下巴加密。正面左右各取半宽，侧面记录前后交点，剔除耳、睫毛、配件的轮廓。正侧冲突时要保住已确认的眼位和五官间距。
- `head_lab.py` 的设计坐标是 x 向右、y 向后、v 向下，前方为 −Y。把头高归到 134.08 个设计单位。图像纵坐标 `v = 38 + 134.08 × (像素行 − 颅顶行) / H`。正面半宽 `w = 134.08 × (右缘 − 左缘) / (2 H)`。纯侧鼻尖朝左时，耳前参考竖线附近定深度原点，`y = 134.08 × (像素列 − 原点列) / H`。朝右时反号。按自己的侧图 H 换算。先把新侧图的眼窝和耳根配准到样例坐标再改表格。
- 脚本在主截面上另加鼻、睑、唇、颏和颈部。`sections` 中前缘是**未叠五官的脸底**。描侧图时跳过鼻尖、嘴和真实起伏，补一条顺滑面底，否则鼻梁会叠两遍。脚本也会柔化颅顶、下颌，修改后从实拍重新量，别假定参数就是最后投影。
- 完成正侧后转到 30°、45° 和 60°。两张正投影相同的头，在斜侧依然可能一个扁一个鼓。逐层调前半圈形状和鼻翼外侧过渡，后脑单独处理。只在真实模型上比较最近机位和相邻机位。详见 [审美标准](aesthetics.md) 和 [脸部排查](face.md)。

## 在 Blender 里做一组可比的头

沿用[起步检查](start.md)设置的 `B`、`S` 和 `W`。本组独立创建头和短颈，不加载已有角色。以下是 PowerShell 命令。Bash 或 Zsh 的前两行分别换成 `H="$W/AstraHead_v01"` 与 `mkdir "$H"`，后续用 `"$B"` 替换 `& $B`，跳过 PowerShell 的退出码判断，任一步失败即停。

```powershell
$H = Join-Path $W 'AstraHead_v01'
New-Item -ItemType Directory -Path $H -ErrorAction Stop | Out-Null
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/head_lab.py" -- --out "$H/A.blend" --height-mm 221 --stone
if ($LASTEXITCODE -ne 0) { throw '检查构建日志' }
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$H/A.blend" -P "$S/scripts/proof.py" -- --focus Head --mode beauty --size 768 --samples 12 --views front,turn45,side,low,high3,turn60,rear3 --out "$H/A_review"
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/head_lab.py" -- --spec "$H/A.json" --out "$H/B.blend" --stone --cheek .76
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$H/B.blend" -P "$S/scripts/proof.py" -- --match "$H/A_review/camera.json" --mode beauty --samples 12 --out "$H/B_review"
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$H/B.blend" -P "$S/scripts/audit.py" -- --mesh Head --self --strict --out "$H/B_check.json"
```

`beauty` 保留白模自身的灯光和灰色眼睛。再用 `--mode clay --only Skull` 看去掉眉睫和颜色的脸，检查材质是否遮掉沟槽。比较两张白模时在两边使用相同选项。`--match` 固定画面，不保证两版眼位相同。改变单位、身高或整个对象变换时，先在同一眼高和真实比例下重新配准。

| 选项或 JSON 字段 | 用法 |
|---|---|
| `--height-mm`，`--draft`，`--stone` | 颅顶到颏下点的近似毫米数、稀疏快速稿、灰阶研究。后两项每次明确传入。去掉 `--stone` 就可检查肤色和虹膜。 |
| `--spec` | 读上一版随附 JSON 或其中一部分。命令行参数优先。键用下划线。保留完整 JSON 作为新分支起点。运行 `-- --help` 看值域。 |
| `sections` | 每行 `[v, 半宽, 前深, 后深]`。从 38 严格递增到 172.08，至少 6 行，半宽为正，前深小于后深。复制整表，每次只改连续几行。 |
| `lids` | 每行 `[眼内到眼外的归一坐标, 上睑v, 下睑v]`。首列从 −1 严格递增到 1，至少 6 行。101 < 上睑 < 下睑 < 127。眼角留小间距。 |
| `--eye-spacing`、`--eye-size`、`--eye-down`、`--socket`、`--brow` | 间距、眼形横向尺度、眼区向下偏移、眼窝起伏、眉位。每次改一项，确认内眦、远眼遮挡、睫毛和眼皮仍贴合。 |
| `--cheek`、`--jaw`、`--chin` | 颊面、下颌形和下巴的局部试探。默认截面下，`--cheek .76` 收窄下颊，`--cheek 1.24` 稍放宽。饱满、变宽和转折柔和是不同问题。先做两端值试片看方向。正脸变窄时不能牺牲仰视下颌底。 |
| `--nose`、`--lip-width`、`--parted` | 鼻部塑形、口宽和口缝。口缝在静态头上作神态研究，开口说话还要做口腔和纠形。 |

**可选合页复核。** 无浏览器时直接并排读各目录同名 PNG。 如果 B 偏瘦，与 A 同条件做一遍往宽侧的 C。比较时看眼下转折和耳前下颌，不要用脸宽数字代替判断。

```powershell
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/head_lab.py" -- --spec "$H/A.json" --out "$H/C.blend" --stone --cheek 1.24
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$H/C.blend" -P "$S/scripts/proof.py" -- --match "$H/A_review/camera.json" --mode beauty --samples 12 --out "$H/C_review"
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/compare.py" -- --take "A 原案" "$H/A_review" --take "B 收" "$H/B_review" --take "C 放" "$H/C_review" --out "$H/compare.html" --embed
```

## 合回角色

**头高不含颈。** `Head` 的包围盒包括颈部。用颅顶至前方颏底的高差计算，再用鞋底至颅顶的高差除以它。报告是否含鞋跟、帽子和头发。`--fit-landmarks` 对本套中性头的求值网格取正中、靠前的颏底与颅顶，先按实测值装配，再加 `--scale`、`--up` 和 `--back`。不加时按设计值对齐。若头已改姿势、旋转或换坐标系，先手动标记，别套这个筛选。用 `--without-hair` 另存一个去发分支，或在复拍时隐藏 `03 Hair` 检查侧面。

### 两个练习工程之间的自动装配

若全身来自本技能的 `start.py`，详细头来自 `head_lab.py`，可用以下脚本在新副本中试装。先运行 [起步](start.md) 和上面的头雕例子。这里以 B 为示例，将选中的截面再出一颗彩头。若选 A 或 C，替换下一行里读取的 JSON 文件名。

```powershell
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/head_lab.py" -- --spec "$H/B.json" --out "$H/B_color.blend"
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$O/study.blend" -P "$S/scripts/assemble.py" -- --head "$H/B_color.blend" --fit-landmarks --out "$O/fitted.blend"
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$O/fitted.blend" -P "$S/scripts/proof.py" -- --focus Head --margin 1.46 --mode beauty --samples 10 --views front,turn45,side,low3,back --out "$O/fitted_detail"
& $B -b --factory-startup --disable-autoexec --python-exit-code 1 "$O/fitted.blend" -P "$S/scripts/proof.py" -- --match "$O/body/camera.json" --mode beauty --samples 4 --out "$O/fitted_body"
```

`assemble.py` 把眼、眉、头和颈作为一组等比缩放到全身稿的头高，先对齐颏底。`--scale .98` 缩头 2%，`--back .02` 向后移 2% 头高，`--up .01` 提高 1% 头高，`--without-hair` 隐藏练习发型。每次从原始起稿文件另存。细头在 `07 Head study`，旧头与起稿颈隐藏。极端比例、手工修改过的坐标及其他角色要重新对齐。看原始正侧和仰视，修颈口、发根、眼睛遮挡和肤色。该脚本只用于构型校验，未焊接、未转权重。

### 自建角色的合回方法

保留头雕的 `Character` 及其子集合 `Skull`、`Eyes`、`Mouth`，不要带入 `Studio`。按眼线和颈根对齐，所有挂件和眼部一起做等比变换。起稿已有名为 `Character` 的集合时先给导入的集合改名。隐藏粗头，确认新旧颈口的高度、截面径和朝向。要连续变形时删去相交的封盖，在锁骨以上建立几圈过渡并桥接，再分配头颈权重。只做静态也要检查仰视台阶和背面接缝。装上发型复看额头露白、刘海投影、耳侧负形与后脑厚度。回到全身检查头身比。

这套工具输出高密度静态试形网格，适合逐轮校正和提取截面。不同角色的耳位、眶口、嘴型偏差较大时要在工作副本中重写对应局部函数，不能只拨参数。需要表情时另按 [骨架与动态](motion.md) 验证眼口环线、闭合、权重和纠形。交付以角色本身的多角度实拍为准。

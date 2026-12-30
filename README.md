# Astra 二次元角色建模

用 Codex 和 Blender 根据原画制作二次元角色。已有模型也可以只改一个部位，或修复抬手、走路时的变形。

[下载技能包](https://raw.githubusercontent.com/yeyuhants-prog/astra-anime-character/main/astra-anime-character.zip) · [安装方法](#安装方法) · [使用示例](#使用示例)

## 作品示例

| 白龙娘 | 千问大小姐 |
| :---: | :---: |
| [![白龙娘半身像](images/xinglv-portrait.png)](images/xinglv-portrait.png) | [![千问大小姐半身像](images/qwen-portrait.png)](images/qwen-portrait.png) |
| [![白龙娘全身与龙翼](images/xinglv-full.png)](images/xinglv-full.png) | [![千问大小姐全身与服饰](images/qwen-full.png)](images/qwen-full.png) |

以上图片均由 Blender 渲染，点击可查看原图。技能包包含建模指南和辅助脚本，不含示例角色的模型文件。

## 安装方法

1. 先安装 Blender。确认 Codex 能启动它，并能读写项目文件夹。
2. 下载并解压技能包，把 `astra-anime-character` 文件夹放入 [Codex 的个人技能目录](https://developers.openai.com/codex/skills/#where-codex-loads-local-skills)。Windows 为 `%USERPROFILE%\.agents\skills\`，macOS 和 Linux 为 `~/.agents/skills/`。目录不存在时可以新建。
3. 打开 `astra-anime-character` 文件夹，确认能直接看到 `SKILL.md`。新建 Codex 对话，输入 `$astra-anime-character`，再写明要做的事。若找不到技能，请重启 Codex。

## 使用示例

### 根据原画制作角色

附上原画，说明模型用途和要保留的特征。如果只提供角色名，Codex 会先查找原画，请你选定造型。

> $astra-anime-character 按这张原画制作静态角色，保留发型、瞳色和服装花纹。先补齐并核对正面、45°、侧面和背面参考图，再建模。请交付可编辑的 `角色.blend`、全身三视图和面部特写。

### 只修改一个部位

提供工程路径和问题截图。若工程使用外部贴图，请保留贴图文件夹。

> $astra-anime-character 打开 `角色.blend`，只调整下颌，让侧面从下巴到颈部的线条更自然。保留正面的脸型和五官。另存工程，用相同的镜头和灯光，把修改前后的正面、45°、侧面和仰视放在一张图上。

### 修复动作中的变形

指出动作名称和出问题的帧。附上视频可以帮助定位问题。

> $astra-anime-character 修复 `角色.blend` 里的挥手动作。第 32 帧抬手时，肩膀出现凹陷。先检查骨骼位置和转动方向，再按需调整骨骼对肩部的影响范围。保持原来的节奏，另存工程，并对比修改前后第 24 至 40 帧的视频。

**运行条件**　补画参考图需要图像生成功能。若当前环境无法运行 Blender，Codex 可以提供脚本，但无法验证模型或渲染效果。

## 开源许可与署名

本项目的原创代码和文档采用 [MIT 许可证](LICENSE)。你可以修改、公开发布和商用。分发代码副本或其中的实质性部分时，请保留版权声明和许可声明，随附完整的 LICENSE 文件即可。

用本工具制作的模型可以公开发布和商用。请在模型介绍、作品说明或致谢中注明工具出处，格式不限。例如：

> 建模工具：[Astra 二次元角色建模](https://github.com/yeyuhants-prog/astra-anime-character)

如模型包含本项目享有权利的示例网格等素材，注明上述出处即可使用、修改、发布和商用这些素材。第三方原画、角色和其他素材仍按各自的授权使用。

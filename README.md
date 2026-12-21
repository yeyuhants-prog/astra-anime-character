# Astra 二次元角色建模

给 Codex 使用的 Blender 角色制作与精修技能。支持从参考图或已有工程开始，分阶段检查角色轮廓、头脸、身体、手足、服装、绑定和动作。

## Blender 渲染作品

| 白龙娘 · 星律 | 千问大小姐 · 疏影 |
| :---: | :---: |
| [![星律在星空下的半身肖像](xinglv-portrait.png)](xinglv-portrait.png) | [![疏影的月夜荷塘肖像](qwen-portrait.png)](qwen-portrait.png) |
| [![星律的全身造型与龙翼](xinglv-full.png)](xinglv-full.png) | [![疏影的全身造型与亭台布景](qwen-full.png)](qwen-full.png) |

点击图片可查看原尺寸渲染。星律的肖像和全身图分别来自 2.5.1 和 2.4 版。千问的两张图均来自「疏影 · 弧面」工程。模型工程未收录在技能安装包中。

## 安装

1. 下载 [astra-anime-character.zip](./astra-anime-character.zip)。
2. 解压后把整个 `astra-anime-character` 文件夹放进 `~/.codex/skills/`。Windows 下对应 `%USERPROFILE%\.codex\skills\`。
3. 确认 `astra-anime-character/SKILL.md` 中间没有多套一层同名文件夹。开启新的 Codex 对话，输入 `$astra-anime-character` 和建模需求。

## 使用示例

> $astra-anime-character 根据我提供的角色原画检查 Blender 模型。先做同机位的正面、45°、侧面和仰视对照，再只调整肩颈和手腕，另存工程。

安装包包含技能说明、界面配置、10 份参考指南和 8 个 Python 脚本。实际建模需要可用的 Blender 环境。角色资产和 Blender 程序需自行准备。


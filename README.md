# Astra 二次元角色建模

把原画、设定或已有 Blender 工程交给 Astra。它会与你确定参考图，制作可编辑的三维角色，用同机位实拍检查脸型、眼神、衣装和动作变形。

[下载技能 ZIP](https://raw.githubusercontent.com/yeyuhants-prog/astra-anime-character/main/astra-anime-character.zip) · [技能入口](SKILL.md) · [实拍案例与返工方法](references/decisions.md)

[![千问、溟月、星律的同光同机位头肩实拍](images/cast.jpg)](images/cast.jpg)

## 安装与调用

使用具备读图、生图、代码执行能力的 Astra 等智能体，并让它能启动 Blender。脚本用 Blender 自带的 Python。已在 Windows 和 Blender 5.2.5 LTS 上验证。

完整解压上面的 ZIP，把 `astra-anime-character` 文件夹放入 [Codex 技能目录](https://learn.chatgpt.com/docs/build-skills)。也可以在项目根目录直接克隆，二选一即可。

```sh
git clone --depth 1 https://github.com/yeyuhants-prog/astra-anime-character.git .agents/skills/astra-anime-character
```

开新对话，附上已有资料，输入 `$astra-anime-character` 并描述目标。没有主图时可以从一句话开始。

> $astra-anime-character 做一位银发的星图绘师。先给我几张不同气质的设计图，等我选中，再用原图补视角。先看去发头模的转面。

> $astra-anime-character 修这份工程。保留正脸和下巴，检查 35° 时鼓起的侧颊。另存副本，给我同镜头的修改前后图。

## Blender 实拍

| 千问 · 执扇 | 溟月 · 月汐 | 星律 · 皓月 |
| :---: | :---: | :---: |
| [![千问执扇全身](images/qwen-full.jpg)](images/qwen-full.jpg) | [![溟月全身](images/mingyue-full.jpg)](images/mingyue-full.jpg) | [![星律挥手全身](images/xinglv-full.jpg)](images/xinglv-full.jpg) |
| [千问近景](images/qwen-portrait.jpg) | [溟月近景](images/mingyue-portrait.jpg) | [星律近景](images/xinglv-portrait.jpg) |

[侧颊转折](references/examples/jaw.jpg) · [肩臂和手势](references/examples/gesture.jpg) · [发束与后裙](references/examples/cloth.jpg)

这些画面来自多轮制作的工程。技能包附有工作指令、实拍案例和辅助脚本，不含角色模型、原画、动作库或 Blender。新环境可让 Astra 按[运行约定](references/start.md)离线自检。

## 开源许可与署名

本项目的原创代码和文档采用 [MIT 许可证](LICENSE)。再分发请保留版权声明和许可声明。用本工具制作的模型可公开发布和商用，请注明[工具出处](NOTICE.md)。第三方原画、角色和其他素材仍按各自的授权使用。

> 建模工具：[Astra 二次元角色建模](https://github.com/yeyuhants-prog/astra-anime-character)

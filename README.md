# Bloodwood Dungeon 汉化项目

## 游戏信息

- 原名：Bloodwood Dungeon
- 中文名：血木地牢（暂译）
- 开发商及发行商：Nimavoha Interactive
- 发行平台：Steam（Windows，App ID 2929130），2024 年 4 月 29 日发行
- 引擎：Unity 6000.3.9f1（Mono，本机 Steam Build 23077996）
- 原语言：英语

## 游戏简介

这是一款受经典冒险游戏书启发的文字奇幻 RPG。玩家在地牢里通过阅读和选择来推进探索，处理陷阱和谜题，参加回合制战斗并收集战利品。[Steam 商店](https://store.steampowered.com/app/2929130/Bloodwood_Dungeon/)

## 汉化目标

- 范围：剧情、对话、选项、界面及图片文字
- 目标语言：简体中文
- 图片文字翻译：启用，见 `localization_project.json`

## 技术栈

| 环节 | 工具 | 版本 |
| --- | --- | --- |
| 提取 | dnSpy Console、Mono.Cecil、UnityPy | UnityPy 1.25.4 |
| 翻译 | StaticHanHua API 工作流 | 本地优先级配置选用 Codex CLI |
| 回填 | Mono.Cecil、UnityPy、TextMeshPro、思源宋体 | UnityPy 1.25.4，Unity 6000.3.9f1 |

## 文本提取

- 共 1,805 条原文。程序集 1,487 条，覆盖序章、七组剧情构建入口中的剧情与选项、物品、战斗和镜阵方位。场景 318 条，覆盖界面、地图和进度。
- 用 dnSpy Console 6.1.8 检查显示路径，再用 `Scripts/ManagedText` 枚举 `Assembly-CSharp.dll` 的字符串。用 `Scripts/extract_text.py` 读取场景字段，生成单列 CSV、来源映射、语境和本机原件 SHA-256。相同原文在不同资源位置独立编号。用 `--source-only` 复验 1,805 条。
- 保留内部图像、音效、成就和镜阵状态键。剔除闲置的 Steam 宣传样板和界面按钮占位文字。地图上两个由单字母对象拼成的 BLOODWOOD 地名需在回填时按整体布局处理。
- `Scripts/export_images.py` 导出 145 张纹理及来源清单。主菜单对象 `Canvas/MetaGame/MainMenuScreen/Title_image` 引用 `sharedassets1.assets#9`。

## 图片文字提取

- 145 张纹理按像素去重为 140 张。使用 PP-OCRv6 medium CUDA 扫描全量纹理，本地 Qwen3-VL 8B 复核 38 张，对话代理查看 19 张候选并确认 5 处字样。筛选排除 102 张，未逐张人工确认。
- 确认主菜单标题 BLOODWOOD DUNGEON。相同贴图还出现在两个闲置宣传纹理中。保持 Unity 与开发商品牌图，Greymarsh 徽标仅用于闲置宣传组件。各贴图来源和确认区域记录在图片映射中。

## 翻译

- 常规文本 1,805 条已完成术语审校、独立润色和逐条语义审校，保留 `[ENEMY]`、`[DAMAGE]` 和 Unity 富文本标签。冻结 15 项人物类词条与 48 项术语，150 条随机试译通过程序检查。
- 试译中调整查克西亚族称的核心译名并修复地图标签的换行问题。润色阶段从两条已保存答复恢复实际换行；独立审校修正赫卡塔台词的句意和提交证据。最终轮无遗留争议。见 [正式导出报告](TranslateFiles/reports/final_validation.json)。
- 图片文字 5 条单独审校并导出，主菜单标题采用「血木地牢」，其余 4 条保持原文。

## 图片文字合入

- 以原图 2000 × 1125 为基准清除透明标题层，另用思源宋体重字绘制「血木地牢」。查看清字底图与成图，确认无原字残影或裁切。重新序列化后从 `sharedassets1.assets#9` 读回核对像素。

## 回填

- 用原文在隔离目录回放 1,487 处程序集字符串和 318 个场景字段。正式载荷逐处读回，另验证两处战斗句尾，确保「你被〔敌人〕击中」之类的句子保留完整谓语。
- 已同步至本机 Steam Windows Build 23077996。5 个文件均通过 SHA-256 校验，重复安装无需写入。载荷位于 `Work/local-payload-verified/`，3 份原件备份位于 `Work/original-build-23077996/`。
- 从 Steam 启动即可测试。待实机走查主菜单、开场剧情、地图与战斗排版。需要恢复原版时，在项目目录运行 `python Scripts/install_patch.py --payload Work/local-payload-verified --restore`。
- 原版存档保存当前剧情段落与选项的文本快照，读档会恢复快照。旧档首次载入的这一幕可能仍显示英文，需单独验证跨幕及再次存档的表现。

## 已知问题

## 版本记录

- 2026-12-07 初始化汉化项目工作区。
- 2026-12-07 完成常规文本与标题汉化，安装到本机 Steam Build 23077996，待实机走查。


## 开发与重建

从 [GitHub Releases](https://github.com/zfyu222/bloodwood-dungeon-hanhua/releases/) 下载玩家补丁。开发文件包括 [常规译文](bloodwood-dungeon_text_translated.csv)、[资源映射](bloodwood-dungeon_text.mapping.json)、[图片译文](bloodwood-dungeon_images_text_translated.csv)、[图片映射](bloodwood-dungeon_images_text.mapping.json) 和 [中文标题资源](ReleaseAssets/title/IMAGE_PATCH_MANIFEST.json)。

将本工程放在 [StaticHanHua](https://github.com/zfyu222/StaticHanHua) 的 `Projects/bloodwood-dungeon` 下，将 `Game` 目录联接到原版 Steam Windows Build 23077996。使用 Python 3.12、UnityPy 1.25.4、TypeTreeGeneratorAPI、Pillow、fontTools 和 .NET 8 SDK。工作区提供 `Tools/BepInEx/bin/Unity.Mono/Mono.Cecil.dll`、`Tools/Fonts/NotoSC/NotoSerifSC-variable.ttf` 及共用资源映射工具。在项目目录执行以下命令。

```powershell
New-Item -ItemType Directory -Force Work | Out-Null
dotnet run --project Scripts/ManagedText -c Release -- 'Game/Bloodwood Dungeon_Data/Managed/Assembly-CSharp.dll' Work/managed.json
python Scripts/extract_text.py --source-only
python Scripts/build_patch.py --image-patch ReleaseAssets/title --output Work/rebuilt
```

[构建程序](Scripts/build_patch.py)从本机原版重建英文对照并逐条核对映射，回读程序集文字、场景字段和标题像素。[本机安装程序](Scripts/install_patch.py)核对载荷并保留受影响原件。[发布构建入口](Scripts/package_release.py)使用工作区的 Windows 差分工具、原件备份及正式验收库。随包附有[字体许可](Scripts/NotoSerifSC-OFL.txt)。

## 对外发布

- 首版文件名为 `Bloodwood Dungeon_子非鱼汉化1.0.zip`，适用 Steam Windows Build 23077996。安装包从玩家本机原件重建三份游戏资源，并安装中文字体及字体支持组件。
- 在含中文与空格的路径隔离验证安装、重复安装、卸载、重装与异常原件保护。
- [发布封面](Dispatch/Artwork/title.png)使用原创插画，见[制作记录](Dispatch/Artwork/source.json)。

- v1.0 的 ZIP 已解压回放安装、重复安装和卸载。ZIP 的 SHA-256 为 `45f61776dca7d6a01e906bfbbf2f30d56a8db2f3e13f417c7ad2662ce6fc7da8`。

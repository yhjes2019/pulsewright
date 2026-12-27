# Pulsewright · Zotero 端

Zotero 插件端。同一个 Pulsewright，换了一个宿主：Obsidian 端管「整理与复盘」，Zotero 端管「检索与思维模式」。

## 一句话定位

选中一篇文献，回答六个问题，把「我为什么把它存进来」变成可回看的记录。

| 序 | 问题 | 数据来源 | 谁来写 |
|---|---|---|---|
| 1 | 这本文献讲了什么 | 题录 + 摘要 | 自动 |
| 2 | 我为什么选它 | 加入日期、分类、标签、有无 PDF、库内相近篇数 | 自动出提示，人写一句话 |
| 3 | 库里有相关的吗 | 全库 TF-IDF 相似度 | 自动 |
| 4 | 有没有更优解 | 与最相近一篇逐项对比 | 自动 |
| 5 | 读完还有哪些问题 | 人的输入 | 人写，可存成子笔记 |
| 6 | 下一本该读什么 | 相似度 + 新旧 + 同类型 | 自动 |
| — | 这个库的整体画像 | 条目数、可读篇数、缺摘要、重复题名、月度入库、标签分布 | 自动 |
| — | 你的阅读痕迹 | 批注数、页码分布、颜色 | 自动 |
| → | 接下来读什么（3.0.0） | 全库阅读队列：半答的排最前，未开始的按加入时间 | 自动 |
| — | AI 追问（3.0.0，可选） | 题录 + 摘要 + 你写的第 2、5 问 | 自带 key，点按钮才发 |

## 安装

下载 [`pulsewright-3.0.0.xpi`](https://gitee.com/yhjes2019/pulsewright/releases/download/3.0.0/pulsewright-3.0.0.xpi)（GitHub 镜像在 [releases](https://github.com/yhjes2019/pulsewright/releases/tag/3.0.0)），然后 Zotero 7 → 工具 → 插件 → 齿轮 → **Install Plugin From File**。侧载安装后 Zotero 默认禁用，需在插件页手动启用。

需要 Zotero 7.0 以上。装完不用重启，图标直接出现在文献列表工具栏。

自动更新走 `updates.json`，指向同一份发布产物，不需要你手动盯版本。

## 怎么打开

四个入口，任选其一：

- 文献列表工具栏的脉冲图标（常驻可见）
- 右键任意文献 → 六问
- 菜单 工具 → 六问
- 快捷键 `Ctrl/Cmd + Shift + 6`

## 技术形态

| | 说明 |
|---|---|
| 形态 | bootstrapped extension（不是 WebExtension 页面） |
| 入口 | 顶层 `install / startup / shutdown / uninstall` + `onMainWindowLoad` |
| 界面 | XUL `<panel>` 弹窗（自绘 HTML 内容） |
| 网络 | 默认零网络请求，全本地计算；可选 AI 追问（BYOK），只在点按钮时发一次 |
| 写入 | 只写 Zotero 子笔记（带 `<!-- pulsewright-six -->` 标记），不改题录字段 |

## 目录

```
bootstrap.js            插件生命周期、加载脚本、注册入口
manifest.json           Zotero 插件清单（id: pulsewright@luo.dev）
content/scripts/core.js 纯函数层：分词、TF-IDF、相似度、批注画像、六问文本、阅读队列、AI 请求构造
content/scripts/sixpane.js 界面层：弹窗、九段渲染、四个入口、AI 追问、接下来读什么
content/icons/          品牌图标（透明底）
locale/{en-US,zh-CN}/   节头与菜单文案
tests/core.test.js      纯函数层单元测试
```

`core.js` 零宿主依赖：不出现 `Zotero.`，也不出现 DOM，可以直接用 Node 跑。

## 测试

```bash
node tests/core.test.js      # 纯函数层，142 条
node tests/render.test.js    # 界面层冒烟，49 条
```

当前 142 + 49 条断言全通过。

## 打包

```bash
python build_xpi.py          # 产物进 dist/
```

打出来的是 zip 改名 `.xpi`，只含运行必需文件（`bootstrap.js`、`manifest.json`、`content/`、`locale/`），不带 tests 与 README。

在 Zotero 里：工具 → 插件 → 齿轮 → Install Plugin From File。侧载安装后 Zotero 默认禁用，需在插件页手动启用。

## 接下来读什么（3.0.0）

面板最后多了一段「→ 接下来读什么」：把全库按「六问答了几问」排一个队——答了一半的排最前（写了第 2 问或第 5 问其中一问的都算半答），没开始的按加入时间从新到旧。标题旁显示 `已答完 X/Y`。点一条就切到那篇文献。

## AI 追问（3.0.0，BYOK，默认关闭）

第 5 问下面有两个按钮：

- **AI 接口** —— 展开三项设置：接口地址（任何 OpenAI 兼容接口，如 `https://api.deepseek.com/v1`、`http://127.0.0.1:11434/v1`）、模型名、API Key。存在本机 Zotero 设置项（`pulsewright.ai.*`）里，不进笔记、不进导出。本机地址（localhost / 127.0.0.1 / 局域网）可以不填 Key。三项留空 = 一个请求都不发。
- **AI 追问** —— 把这篇的题录、摘要（最多 900 字）和你写的第 2、5 问发给模型，返回 3–5 个追问；点一条就加到第 5 问的输入框里，再点「保存到子笔记」存起来。

不配接口时按钮只会把设置面板展开，网络请求一次都不会发生。

## 与 Obsidian 端的关系

两端共用同一套设计语言、术语、品牌与版本号，但**代码不共享**：Obsidian 端跑在 Obsidian 进程里用它的 API，
Zotero 端跑在 Zotero 进程里用 `Zotero.Items`。强行抽象成一份反而两边都别扭。

`core.js` 是唯一计划复用的一层——Obsidian 端 1.1.0 抽 `core/` 时可以对照这里的实现。

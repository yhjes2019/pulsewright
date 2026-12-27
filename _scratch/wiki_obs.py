import os, re, io

W = 'docs/wiki'
os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/..')

# ---------- rename view page ----------
src = os.path.join(W, 'Obsidian-十一个视图.md')
dst = os.path.join(W, 'Obsidian-十二个视图.md')
raw = open(src, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')
t = t.replace('# Obsidian 的十一个视图', '# Obsidian 的十二个视图', 1)
t = t.replace('十一个视图分四栏', '十二个视图分四栏', 1)

old_row = "| 知识复盘 | 把该回头看的笔记挑出来，替你复习。 |\n"
assert old_row in t
t = t.replace(old_row, old_row + "| 下一步 | 三张清单：悬而未决的问题、开了头的草稿、标签热度变化；还能让 AI 出这周该问自己的问题。 |\n", 1)

anchor = "「笔记地图」管六件事"
assert anchor in t
add = """3.0.0 起，「内容」栏多了一页 **下一步**：

- **悬而未决的问题** — 扫全库正文，挑出以问号结尾的行，以及带 `TODO` / `FIXME` / `待查` / `待补` / `待读` / `待确认` / `待解决` / `待办` 的行，按笔记最近修改时间从近到远排，最多 24 条。点一条直接打开那篇笔记。
- **开了头的草稿** — 1–120 词、且至少两天没动过的笔记（最多 12 篇）。
- **标签热度变化** — 近 30 天对比前 30 天：这段时间改过的笔记里，哪些标签出现次数变多（升温）、哪些变少（降温）。
- **AI 提问** — 配好 AI 接口后（见 [设置项](设置项)），点一下按钮，把上面三张清单交给你自己配置的模型，返回 3–5 个「这周该问自己的问题」。

「知识复盘」页最下面同时多了一张 **AI 复盘** 卡：选区间（这一周 / 近 30 天）和语气（平实 / 教练 / 尖锐），可选是否带笔记路径，点一下得到一段不超过 300 字的复盘（总体判断 + 2–3 条依据 + 1 个下周动作），可复制、可写入 `复盘/AI复盘-<日期>.md`。两处 AI 都**默认关闭**：不填接口不点按钮，一个请求都不发。

"""
t = t.replace(anchor, add + anchor, 1)
open(dst, 'w', encoding='utf-8', newline='').write(t)
os.remove(src)
print('view page renamed')

# ---------- sidebar ----------
p = os.path.join(W, '_Sidebar.md')
s = open(p, encoding='utf-8', newline='').read()
s = s.replace('[Obsidian 的十一个视图](Obsidian-十一个视图)', '[Obsidian 的十二个视图](Obsidian-十二个视图)')
open(p, 'w', encoding='utf-8', newline='').write(s)

# ---------- cross links in all wiki pages ----------
for f in os.listdir(W):
    if not f.endswith('.md'):
        continue
    p = os.path.join(W, f)
    s = open(p, encoding='utf-8', newline='').read()
    s2 = s.replace('Obsidian-十一个视图', 'Obsidian-十二个视图').replace('Obsidian 的十一个视图', 'Obsidian 的十二个视图')
    if s2 != s:
        open(p, 'w', encoding='utf-8', newline='').write(s2)

# ---------- Home ----------
p = os.path.join(W, 'Home.md')
s = open(p, encoding='utf-8', newline='').read()
s = s.replace("| Obsidian 端 | Obsidian 1.6+ | 社区插件 | 2.0.0 |", "| Obsidian 端 | Obsidian 1.6+ | 社区插件 | 3.0.0 |")
s = s.replace("| Zotero 端 | Zotero 7 – 10 | bootstrapped 扩展 | 2.0.0 |", "| Zotero 端 | Zotero 7 – 10 | bootstrapped 扩展 | 3.0.0 |")
s = s.replace("| DSH 端 | DeepSeek Harness | 侧栏面板插件 | 2.0.0 |", "| DSH 端 | DeepSeek Harness | 侧栏面板插件 | 3.0.0 |")
s = s.replace("1. **全本地。** 不联网、不注册、不发任何请求。",
              "1. **默认全本地，AI 可选自带 key。** 不注册、不登录、没有账号体系；不配 AI 接口就一个请求都不发。配了之后只在点「AI 复盘 / 问 AI / 问 AI 这周写什么」时才把当次统计摘要发到你填的那个地址（OpenAI 兼容接口）。")
old = "`main` 分支是已发布版本，当前三端同为 `2.0.0`。"
assert old in s
s = s.replace(old, "`main` 分支是已发布版本，当前三端同为 `3.0.0`。")
old_ver_marker = "三端的算法内核还是同一份，发版时对齐"
assert old_ver_marker in s
new_ver = """3.0.0 的主题是「下一步」与「可选的 AI」，三端同版本：

- **Obsidian 端** — 新增第 12 个页面「下一步」（悬而未决的问题 / 开了头的草稿 / 标签热度变化）；知识复盘页多一张「AI 复盘」卡、下一步页多一张「AI 提问」卡（BYOK，默认关闭，设置里填 OpenAI 兼容接口）。
- **Zotero 端** — 七段面板之后再加一张「接下来」卡（逐篇阅读推进：六问里写了几个、哪几段还空着），以及「AI 追问」（用元数据 + 摘要 + 你自己的答案，让模型给出下一个该追的问题）。
- **DSH 端** — 新增「思考」页（悬而未决 / 草稿 / 标签热度），`/api/ai/*` 路由与 `writing_pulse_think` 工具，AI 复盘与 AI 提问卡片；与另外两端同一套 BYOK 规则。

2.0.0 让三端重新对齐，各自补上自己缺的那块：

- **Obsidian 端** — 笔记地图的搜索连正文一起搜，命中处给出上下文片段；知识复盘多一张「写作节律」卡（近 30 天的写作天数、会话段数、累计分钟、深度日）；今日回顾的那篇旧笔记直接带出开头一段。
- **Zotero 端** — 面板从六段变七段，新增「这个库的整体画像」：条目数、可读篇数、缺摘要、重复题名、月度入库柱、标签分布；头部多一条七问完成度进度条。
- **DSH 端** — 月相日历改成稀疏传输（只发有数据的日子，同一份数据体积压到原来的六成）；新增今日回顾、写作节律、正文检索、7×24 写作网格。

三端的算法内核还是同一份，发版时对齐"""
s = s.replace(old_ver_marker, new_ver, 1)
open(p, 'w', encoding='utf-8', newline='').write(s)
print('Home ok')

# ---------- 设置项 ----------
p = os.path.join(W, '设置项.md')
s = open(p, encoding='utf-8', newline='').read()
old_row = "| 备份含速记 | 关 | 打开后备份会包含速记内容。默认不含。 |\n"
assert old_row in s
s = s.replace(old_row, old_row + """| AI 接口地址（3.0.0） | 空 | OpenAI 兼容接口，如 `https://api.deepseek.com/v1`、`https://api.openai.com/v1`、`http://127.0.0.1:11434/v1`。三项都留空 = 不启用 AI，完全离线。 |
| AI 模型名（3.0.0） | 空 | 如 `deepseek-chat`、`gpt-4o-mini`、`qwen2.5:7b`。 |
| AI API Key（3.0.0） | 空 | 只存在本机插件 `data.json` 里；本机地址（localhost / 127.0.0.1）不填也能用。 |
""", 1)
s += """
## AI 复盘（3.0.0，可选）

填好上面三项后：

- **知识复盘页 → AI 复盘**：选区间（这一周 / 近 30 天）与语气（平实 / 教练 / 尖锐），可选「带上笔记路径」。请求发给 `{接口地址}/chat/completions`，`Authorization: Bearer <Key>`。
- **下一步页 → AI 提问**：把三张清单（问题 / 草稿 / 标签热度）交给模型，返回 3–5 个这周该问自己的问题。

发出去的内容只有区间统计摘要（天数、贡献分、词数、新建数、内链、修订、活跃天数、最高一天、标签列表，以及可选的最多 12 条改动笔记路径），**不含正文**。结果可复制、可写入 `复盘/AI复盘-<日期>.md`。

不填接口，两张 AI 卡只会显示一句提示，界面其余部分照常工作。
"""
open(p, 'w', encoding='utf-8', newline='').write(s)
print('settings wiki ok')

# ---------- 隐私与数据 ----------
p = os.path.join(W, '隐私与数据.md')
s = open(p, encoding='utf-8', newline='').read()
old = "- **不联网。** 三端都不发任何网络请求。"
assert old in s
s = s.replace(old, "- **默认不联网。** 不配 AI 接口，三端都不发任何网络请求。配了 AI（3.0.0 起可选）后，只有你点 AI 按钮时才会把当次统计摘要发给你自己填的那个 OpenAI 兼容接口。", 1)
s = s.replace("三端都只读，都不上传。这不是「我们先收集再承诺不卖」——是没有收集这一步。",
              "三端都只读，默认不上传。这不是「我们先收集再承诺不卖」——是没有收集这一步。开启 AI 复盘后，发出去的只有上面列出的统计摘要，发到哪由你填的接口地址决定。", 1)
s += """
## AI 复盘会发出去什么（3.0.0，可选）

只有两处会发请求，且都必须由你亲手点按钮：

- **AI 复盘**：区间起止日期、天数、贡献分（本段与上一段）、词数（本段与上一段）、新建数、内链数、修订次数、活跃天数、最高一天、**标签列表（最多 10 个）**、改动最多的笔记路径（最多 12 条，选框可关）。
- **AI 提问**：最多 8 条悬而未决的问题原文、最多 6 篇草稿的标题与词数、升温/降温标签。

**不发任何笔记正文**（问题原文本身是笔记中被挑出来的那一行，属于会发出的部分——不想发就不点，或先删掉敏感问题）。

API Key 只存本机 `.obsidian/plugins/pulsewright/data.json` 的 `settings.ai.apiKey`，不进导出、不进分享卡、不进周报。分享库时不要连 `data.json` 一起分享。
"""
open(p, 'w', encoding='utf-8', newline='').write(s)
print('privacy wiki ok')

# ---------- 开发与测试 ----------
p = os.path.join(W, '开发与测试.md')
s = open(p, encoding='utf-8', newline='').read()
s = s.replace("main.js            Obsidian 端主体（4904 行）", "main.js            Obsidian 端主体（约 5800 行）")
s = s.replace("tests/kp_test.js   Obsidian 端测试（788 行）", "tests/kp_test.js   Obsidian 端测试（约 1000 行）")
s = s.replace("- Obsidian 端 **365 通过 / 0 失败**", "- Obsidian 端 **403 通过 / 0 失败**")
s = s.replace("新写的纯函数要登记进 `main.js` 的 `PURE` 表，测试通过 `P.<函数名>` 调用。",
              "新写的纯函数要登记进 `main.js` 的 `PURE` 表，测试通过 `P.<函数名>` 调用。\n\n3.0.0 起，`fakeObsidian.requestUrl` 是一个返回假 `choices[0].message.content` 的桩；AI 相关测试通过它验证请求体与未配置时的拒绝行为，不真的联网。")
open(p, 'w', encoding='utf-8', newline='').write(s)
print('dev wiki ok')

# ---------- 常见问题 ----------
p = os.path.join(W, '常见问题.md')
s = open(p, encoding='utf-8', newline='').read()
s += """
## 没配 AI，会不会偷偷联网

不会。代码里没有任何写死的 http 地址，也没有 `fetch` / `XMLHttpRequest`。唯一会发请求的是 `obsidian.requestUrl`，只在设置里填了 AI 接口、且你点了「AI 复盘 / 问 AI」按钮时才会调用。三项留空时，界面里的 AI 卡只会显示一句提示。

## AI 复盘返回 401 / 404 / timeout

- **401**：Key 不对或没填（本机地址如 `http://127.0.0.1:11434/v1` 可以不填 Key）。
- **404**：接口地址要带 `/v1` 之类的版本段，例如 `https://api.deepseek.com/v1`；插件会自己在后面拼 `/chat/completions`。
- **timeout / 失败**：检查网络或本机 Ollama 是否启动；错误文字会直接显示在卡片里，重试即可。

## 「下一步」里为什么没有我的问题

它挑的是笔记正文里**以问号结尾的行**，以及带 `TODO` / `FIXME` / `待查` / `待补` 等关键词的行；标题、引用行（`>` 开头）、表格行、代码块围栏行不算。单行长度要在 8–200 字符之间。
"""
open(p, 'w', encoding='utf-8', newline='').write(s)
print('faq wiki ok')

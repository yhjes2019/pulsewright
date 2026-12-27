import io, json, re

# ---------- manifest / package ----------
for f, key in (('manifest.json', 'version'), ('package.json', 'version')):
    d = json.load(open(f, encoding='utf-8'))
    d['version'] = '3.0.0'
    open(f, 'w', encoding='utf-8', newline='\n').write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
print('version bumped')

# ---------- README ----------
P = 'README.md'
raw = open(P, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')

old = "它不发请求。不是「默认关闭」那种不发，是代码里压根没有发请求的那几行——`main.js` 全文只有一句 `require('obsidian')`，没有 `fetch`、没有 `XMLHttpRequest`、没有 `requestUrl`，也没有任何一个 http 地址。断网照常用。"
new = ("**默认不联网。** 不填 AI 接口时，它一个请求都不发——剪藏、统计、复盘、分享卡全部在本地算完，断网照常用。"
       "只有你自己在设置里填好一个 OpenAI 兼容接口（比如 DeepSeek / 本机 Ollama），再亲手点「AI 复盘」或「问 AI」按钮，"
       "它才会用 Obsidian 自带的 `requestUrl` 把当次那一段统计摘要发出去。发什么、发到哪，按钮下面都写着；不点就不发。")
assert old in s
s = s.replace(old, new, 1)

assert '一共十一个页面。' in s
s = s.replace('一共十一个页面。', '一共十二个页面。', 1)

anchor = "**笔记地图** —— 标签云、目录分布、孤儿笔记（没有任何笔记链进来）、断链（链到不存在的标题）、久未更新（阈值可设），加上按标题或路径搜笔记。整张地图可以导出成 Markdown 存回库里。"
assert anchor in s
add = ("\n\n**下一步**（3.0.0 新增）—— 三张清单回答「接下来写什么」："
       "**悬而未决的问题**（笔记里以问号结尾的行、带 TODO / 待查 / 待补 的行，按时间从近到远）、"
       "**开了头的草稿**（1–120 词、至少两天没动的笔记）、"
       "**标签热度变化**（近 30 天对比前 30 天，哪些标签升温、哪些降温）。点任意一条直接打开那篇笔记。"
       "下面还有一张 AI 卡：配好接口后点一下，让模型基于这三张清单给出 3–5 个「这周该问自己的问题」。")
s = s.replace(anchor, anchor + add, 1)

# AI section before ## Zotero 端
z_anchor = "## Zotero 端\n"
assert s.count(z_anchor) == 1
ai_sec = """## AI 复盘（3.0.0，BYOK，默认关闭）

这一版加了两处 AI 能力，都遵守同一条规矩：**没配接口就不存在**。

- **AI 复盘**（知识复盘页最下面）：选区间（这一周 / 近 30 天）和语气（平实 / 教练 / 尖锐），可选是否带上「改动最多的笔记路径」，点一下按钮，模型按「一句总体判断 + 2–3 条依据 + 1 个下周动作」给一段不超过 300 字的复盘。结果可以复制，也可以一键写进 `复盘/AI复盘-<日期>.md`。
- **AI 提问**（下一步页最下面）：把三张清单（问题 / 草稿 / 标签热度）交给模型，让它给 3–5 个这周该问自己的问题。

配置在「设置 → AI 复盘（可选，默认关闭）」，三项：接口地址（任何 OpenAI 兼容接口，如 `https://api.deepseek.com/v1`、`https://api.openai.com/v1`、`http://127.0.0.1:11434/v1`）、模型名、API Key。本机地址（localhost / 127.0.0.1）不填 Key 也能用。Key 只存在本机插件的 `data.json` 里，不进导出、不进分享卡、不进周报。

发出去的东西只有统计摘要：区间天数、贡献分、词数、新建数、内链、修订、活跃天数、最高一天、标签列表，以及（可选）改动最多的最多 12 篇笔记路径。**不发任何笔记正文。**

"""
s = s.replace(z_anchor, ai_sec + z_anchor, 1)

old_priv = "**不联网。** `main.js` 里只有一行 `require('obsidian')`，没有 `fetch`、没有 `XMLHttpRequest`、没有 `requestUrl`，全文也找不到一个 `http(s)://` 地址。断网照常用，功能一个不少。"
new_priv = "**默认不联网。** 代码里没有 `fetch`、没有 `XMLHttpRequest`、没有任何写死的 `http(s)://` 地址；唯一会发请求的地方是 `requestUrl`，只在你填了 AI 接口并点了「AI 复盘 / 问 AI」按钮时才会被调用，目标是你在设置里填的那个地址。不配 AI、不点按钮，断网照常用，功能一个不少。"
assert old_priv in s
s = s.replace(old_priv, new_priv, 1)

old_cnt = "装上就是全部十一个页面。"
assert old_cnt in s
s = s.replace(old_cnt, "装上就是全部十二个页面。", 1)

old_env = "我在 Obsidian **1.15.0**（Electron 43 / Chromium 150）上把十一个页面都过了一遍"
assert old_env in s
s = s.replace(old_env, "我在 Obsidian **1.15.0**（Electron 43 / Chromium 150）上把十一个页面都过了一遍，3.0.0 的新页面与 AI 卡片在同一环境验证", 1)

old_en = "There is no account, no licence key, no trial, no telemetry, and no network code at all. The plugin's only `require` is `require('obsidian')` — no `fetch`, no `XMLHttpRequest`, no `requestUrl`, no URL string anywhere in `main.js`. It works with the machine offline. Your `.md` files are read, never modified; the only writes go to `data.json` and a `Pulse/` folder inside the vault."
new_en = "There is no account, no licence key, no trial, no telemetry, and no network code by default. No `fetch`, no `XMLHttpRequest`, no hard-coded URL anywhere in `main.js`. The only network call is `requestUrl`, and only when you configure an OpenAI-compatible endpoint yourself and click an AI button — the request goes to the endpoint you entered and contains only the period summary described above. Without AI configured the plugin never touches the network. Your `.md` files are read, never modified; the only writes go to `data.json` and a `Pulse/` folder inside the vault."
assert old_en in s
s = s.replace(old_en, new_en, 1)

old_en2 = "- No network: the only `require` in `main.js` is `require('obsidian')`; there is no `fetch`, `XMLHttpRequest`, `requestUrl`, or any URL."
new_en2 = "- No network by default: no `fetch`, `XMLHttpRequest`, or hard-coded URL; the optional AI features only call the endpoint you configure, and only when you click."
assert old_en2 in s
s = s.replace(old_en2, new_en2, 1)

open(P, 'w', encoding='utf-8', newline='').write(s.replace('\n', crlf and '\r\n' or '\n'))
print('README ok')

# ---------- CHANGELOG ----------
C = 'CHANGELOG.md'
c = open(C, encoding='utf-8', newline='').read()
head = "## [2.0.0] - 2026-12-06"
assert head in c
entry = """## [3.0.0] - 2026-12-27

三端同版本到 3.0.0。主题是「下一步」与「可选的 AI」：工具不只告诉你写了多少，还告诉你接下来该写什么；AI 不是默认能力，而是你自己带 key、点一下才发生的一件事。

### 新增

- **下一步页**（第 12 个页面）。三张清单：悬而未决的问题（以问号结尾的行、带 TODO / 待查 / 待补 的行）、开了头没写完的草稿（1–120 词且超过两天没动）、标签热度变化（近 30 天对比前 30 天）。点任意一条打开那篇笔记。
- **AI 复盘**（BYOK，默认关闭）。知识复盘页最下面：选区间（这一周 / 近 30 天）与语气（平实 / 教练 / 尖锐），可选是否带笔记路径，点一下按钮得到一段不超过 300 字的复盘，可复制或写入 `复盘/AI复盘-<日期>.md`。
- **AI 提问**。下一步页最下面：把三张清单交给模型，让它出 3–5 个这周该问自己的问题。
- **设置页 AI 三项**：接口地址（OpenAI 兼容，DeepSeek / OpenAI / 本机 Ollama 都行）、模型名、API Key。全部留空 = 完全离线，一个请求都不发。

### 隐私

- 默认不联网。只有填了接口并亲手点 AI 按钮才会调用 `obsidian.requestUrl`，发送内容仅为区间统计摘要（数字、标签、可选的最多 12 条笔记路径），不含正文。
- API Key 只存在本机插件 `data.json`，不进导出、不进分享卡、不进周报。

"""
c = c.replace(head, entry + head, 1)
open(C, 'w', encoding='utf-8', newline='').write(c)
print('CHANGELOG ok')

import io, re

P = 'src/main.js'
raw = open(P, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')

# ---------- 1) pure functions before PURE ----------
anchor = "const PURE = {\n"
assert s.count(anchor) == 1
funcs = r"""
/* ---------------- v3.0.0：下一步 + AI 复盘 ---------------- */

/* 「下一步」第一张清单：旧笔记里悬而未决的问题（问号结尾的行、TODO / 待查 / 待补…）。 */
function thinkOpen(noteIndex, nowMs, opts) {
  const limit = (opts && opts.limit) || 24;
  const maxLen = 200;
  const out = [];
  const idx = noteIndex || {};
  for (const path in idx) {
    const n = idx[path];
    const body = n && n.body ? String(n.body) : '';
    if (!body) continue;
    const daysAgo = Math.max(0, Math.floor((nowMs - (n.mtime || nowMs)) / DAY_MS));
    const lines = body.split(/\r?\n/);
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      if (!line || line.length < 8 || line.length > maxLen) continue;
      if (/^(#|>|\||```|---)/.test(line)) continue;
      const isTodo = /(TODO|FIXME|待查|待补|待读|待确认|待解决|待办)/i.test(line);
      const isQ = /[?？]\s*$/.test(line);
      if (!isTodo && !isQ) continue;
      out.push({
        path: path,
        title: n.title || path.split('/').pop().replace(/\.md$/i, ''),
        text: line.replace(/^[-*+]\s+/, '').replace(/^\[[ xX]\]\s*/, '').slice(0, maxLen),
        kind: isTodo ? 'todo' : 'question',
        daysAgo: daysAgo
      });
    }
  }
  out.sort(function (a, b) { return a.daysAgo - b.daysAgo; });
  return out.slice(0, limit);
}

/* 第二张清单：开了头没写完的草稿——1~120 词、至少两天没动。 */
function thinkDrafts(noteIndex, nowMs, opts) {
  const minDays = (opts && opts.minDays) || 2;
  const limit = (opts && opts.limit) || 12;
  const out = [];
  const idx = noteIndex || {};
  for (const path in idx) {
    const n = idx[path];
    const words = (n && n.words) || 0;
    if (words < 1 || words > 120) continue;
    const daysAgo = Math.floor((nowMs - (n.mtime || nowMs)) / DAY_MS);
    if (daysAgo < minDays) continue;
    out.push({
      path: path,
      title: n.title || path.split('/').pop().replace(/\.md$/i, ''),
      words: words,
      daysAgo: daysAgo,
      folder: path.indexOf('/') >= 0 ? path.slice(0, path.lastIndexOf('/')) : ''
    });
  }
  out.sort(function (a, b) { return b.daysAgo - a.daysAgo; });
  return out.slice(0, limit);
}

/* 第三张清单：近 N 天 vs 前 N 天的标签热度变化。 */
function thinkMomentum(noteIndex, nowMs, windowDays) {
  const wd = windowDays || 30;
  const w = wd * DAY_MS;
  const cur = {}, prev = {};
  const idx = noteIndex || {};
  for (const path in idx) {
    const n = idx[path];
    const tags = (n && n.tags) || [];
    if (!tags.length) continue;
    const t = (n && n.mtime) || 0;
    let bucket = null;
    if (t >= nowMs - w) bucket = cur;
    else if (t >= nowMs - 2 * w) bucket = prev;
    if (!bucket) continue;
    for (const tg of tags) bucket[tg] = (bucket[tg] || 0) + 1;
  }
  const rising = [], falling = [], keys = {};
  for (const k in cur) keys[k] = 1;
  for (const k in prev) keys[k] = 1;
  for (const k in keys) {
    const a = prev[k] || 0;
    const b = cur[k] || 0;
    if (b > a && b >= 2) rising.push({ tag: k, before: a, now: b });
    if (a > b && a >= 2) falling.push({ tag: k, before: a, now: b });
  }
  rising.sort(function (x, y) { return (y.now - y.before) - (x.now - x.before); });
  falling.sort(function (x, y) { return (x.now - x.before) - (y.now - y.before); });
  return { rising: rising.slice(0, 6), falling: falling.slice(0, 6), windowDays: wd };
}

function thinkBundle(noteIndex, nowMs) {
  const now = typeof nowMs === 'number' ? nowMs : Date.now();
  const idx = noteIndex || {};
  return {
    open: thinkOpen(idx, now),
    drafts: thinkDrafts(idx, now),
    momentum: thinkMomentum(idx, now, 30),
    generatedAt: now
  };
}

const AI_PRESETS = [
  { id: 'deepseek', name: 'DeepSeek', baseUrl: 'https://api.deepseek.com/v1', model: 'deepseek-chat' },
  { id: 'openai', name: 'OpenAI', baseUrl: 'https://api.openai.com/v1', model: 'gpt-4o-mini' },
  { id: 'ollama', name: 'Ollama（本机）', baseUrl: 'http://127.0.0.1:11434/v1', model: 'qwen2.5:7b' },
  { id: 'custom', name: '自定义（OpenAI 兼容）', baseUrl: '', model: '' }
];

function aiConfigOf(settings) {
  const a = (settings && settings.ai) || {};
  const baseUrl = String(a.baseUrl || '').trim().replace(/\/+$/, '');
  const model = String(a.model || '').trim();
  const apiKey = String(a.apiKey || '').trim();
  const isLocal = /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\]|0\.0\.0\.0)(:\d+)?(\/|$)/i.test(baseUrl);
  return {
    baseUrl: baseUrl, model: model, apiKey: apiKey, isLocal: isLocal,
    hasKey: !!apiKey,
    ready: !!(baseUrl && model && (apiKey || isLocal))
  };
}

/* 把统计摘要压成一段给模型看的纯文本数据（不含正文）。 */
function aiPeriodStats(daily, noteIndex, period, nowMs) {
  const days = period === 'month' ? 30 : 7;
  const today = startOfDay(new Date(typeof nowMs === 'number' ? nowMs : Date.now()));
  const start = addDays(today, -(days - 1));
  const cur = summarize(daysInWindow(daily || {}, start, today));
  const prev = summarize(daysInWindow(daily || {}, addDays(start, -days), addDays(start, -1)));
  const tagCount = {};
  const changed = [];
  const idx = noteIndex || {};
  for (const p in idx) {
    const n = idx[p];
    if (!n || (n.mtime || 0) < start.getTime()) continue;
    changed.push({ path: p, words: n.words || 0 });
    for (const tg of (n.tags || [])) tagCount[tg] = (tagCount[tg] || 0) + 1;
  }
  changed.sort(function (a, b) { return b.words - a.words; });
  const tags = Object.keys(tagCount).sort(function (a, b) { return tagCount[b] - tagCount[a]; })
    .slice(0, 10).map(function (k) { return { tag: k, count: tagCount[k] }; });
  return {
    kind: period === 'month' ? 'month' : 'week',
    days: days,
    startKey: dayKeyOf(start.getTime()),
    endKey: dayKeyOf(today.getTime()),
    score: cur.score, words: cur.words, notes: cur.notes, links: cur.links, revisions: cur.revisions,
    active: cur.active, bestKey: cur.bestKey, best: cur.best,
    prevScore: prev.score, prevWords: prev.words, prevActive: prev.active,
    tags: tags,
    changed: changed.slice(0, 12)
  };
}

const AI_TONES = {
  plain: '语气平实、克制，像写给自己的周记',
  coach: '语气像一个靠谱的教练，先肯定再直说问题',
  sharp: '语气直接、尖锐，专挑漏洞，但不对人'
};

function aiReviewPrompt(stats, opts) {
  const tone = (opts && opts.tone) || 'plain';
  const withTitles = !(opts && opts.withTitles === false);
  const system = '你是一个懂知识管理的复盘助手。只依据用户给的数据下判断，不要编造数据里没有的事实。'
    + '输出 Markdown，最多 300 字。结构：一句总体判断；2-3 条依据；1 个具体可执行的下周动作。'
    + (AI_TONES[tone] || AI_TONES.plain) + '。';
  const lines = [];
  lines.push('区间：' + stats.startKey + ' ~ ' + stats.endKey + '（' + stats.days + ' 天）');
  lines.push('贡献分 ' + stats.score + '（上一段 ' + stats.prevScore + '）；新增词数 ' + stats.words
    + '（上一段 ' + stats.prevWords + '）；新建 ' + stats.notes + ' 篇；内链 ' + stats.links
    + ' 条；修订 ' + stats.revisions + ' 次；活跃 ' + stats.active + '/' + stats.days + ' 天；最高一天 '
    + (stats.bestKey || '—') + '（' + (stats.best || 0) + ' 分）；上一段活跃 ' + stats.prevActive + ' 天。');
  if (stats.tags && stats.tags.length) {
    lines.push('这段时间动过的标签：' + stats.tags.map(function (t) { return '#' + t.tag + '(' + t.count + ')'; }).join(' '));
  }
  if (stats.changed && stats.changed.length) {
    if (withTitles) lines.push('改动最多的笔记（' + stats.changed.length + ' 篇）：' + stats.changed.map(function (c) { return c.path.replace(/\.md$/i, ''); }).join('；'));
    else lines.push('这段时间改动过的笔记共 ' + stats.changed.length + ' 篇。');
  }
  return { system: system, user: lines.join('\n') };
}

function aiQuestionsPrompt(think) {
  const th = think || { open: [], drafts: [], momentum: { rising: [], falling: [] } };
  const lines = [];
  lines.push('悬而未决的问题（' + th.open.length + ' 条）：');
  th.open.slice(0, 8).forEach(function (q) { lines.push('· ' + q.text); });
  lines.push('开了头没写完的草稿（' + th.drafts.length + ' 篇）：');
  th.drafts.slice(0, 6).forEach(function (d) { lines.push('· ' + d.title + '（' + d.words + ' 词）'); });
  const mom = th.momentum || { rising: [], falling: [] };
  lines.push('升温标签：' + (mom.rising || []).map(function (r) { return '#' + r.tag + ' ' + r.before + '→' + r.now; }).join(' ') );
  lines.push('降温标签：' + (mom.falling || []).map(function (r) { return '#' + r.tag + ' ' + r.before + '→' + r.now; }).join(' '));
  const system = '你是一个提问教练。读下面这份「下一步」清单，给出 3 到 5 个用户这周该问自己的问题。'
    + '每个问题一句话，一行一个，不要编号解释，不要编造清单里没有的内容。';
  return { system: system, user: lines.join('\n') };
}

function aiParseQuestions(text) {
  const out = [];
  String(text == null ? '' : text).split(/\r?\n/).forEach(function (line) {
    const t = line.trim().replace(/^[-*+]\s*/, '').replace(/^\d+[.、)]\s*/, '').trim();
    if (!t) return;
    out.push(t.slice(0, 160));
  });
  return out.slice(0, 6);
}

"""
s = s.replace(anchor, funcs + anchor, 1)

# ---------- 2) PURE exports ----------
exp_anchor = "  echoLead: echoLead,\n  DEFAULT_SETTINGS: DEFAULT_SETTINGS,"
assert s.count(exp_anchor) == 1
s = s.replace(exp_anchor,
    "  echoLead: echoLead,\n"
    "  thinkOpen: thinkOpen,\n  thinkDrafts: thinkDrafts,\n  thinkMomentum: thinkMomentum,\n  thinkBundle: thinkBundle,\n"
    "  AI_PRESETS: AI_PRESETS,\n  AI_TONES: AI_TONES,\n  aiConfigOf: aiConfigOf,\n  aiPeriodStats: aiPeriodStats,\n"
    "  aiReviewPrompt: aiReviewPrompt,\n  aiQuestionsPrompt: aiQuestionsPrompt,\n  aiParseQuestions: aiParseQuestions,\n"
    "  DEFAULT_SETTINGS: DEFAULT_SETTINGS,", 1)

# ---------- 3) DEFAULT_SETTINGS ----------
ds_anchor = "  includeMemosInBackup: false,\n  settingsVersion: SETTINGS_VERSION\n};"
assert s.count(ds_anchor) == 1
s = s.replace(ds_anchor,
    "  includeMemosInBackup: false,\n"
    "  /* AI 复盘（v3.0.0，BYOK）：三项都留空 = 不启用；只有点「AI 复盘」时才发请求。apiKey 只存本机 data.json。 */\n"
    "  ai: { baseUrl: '', model: '', apiKey: '' },\n"
    "  settingsVersion: SETTINGS_VERSION\n};", 1)

# ---------- 4) TAB_DEFS / MENU_GROUPS / PAGE_HINTS ----------
td_anchor = "  { id: 'review', name: '知识复盘' },\n"
assert s.count(td_anchor) == 1
s = s.replace(td_anchor, td_anchor + "  { id: 'think', name: '下一步' },\n", 1)

mg_anchor = "{ name: '内容', hint: '库里有什么', ids: ['review', 'map', 'insight'] },"
assert s.count(mg_anchor) == 1
s = s.replace(mg_anchor, "{ name: '内容', hint: '库里有什么', ids: ['review', 'think', 'map', 'insight'] },", 1)

ph_anchor = "  review: '把该回头看的笔记挑出来，替你复习。',\n"
assert s.count(ph_anchor) == 1
s = s.replace(ph_anchor, ph_anchor + "  think: '三个清单：悬而未决的问题、开了头的草稿、正在升温或降温的标签。还能让 AI 出几个这周该问自己的问题。',\n", 1)

# ---------- 5) renderTab switch ----------
rt_anchor = "      case 'review': this.renderReview(body); break;\n"
assert s.count(rt_anchor) == 1
s = s.replace(rt_anchor, rt_anchor + "      case 'think': this.renderThink(body); break;\n", 1)

# ---------- 6) renderThink method ----------
memo_marker = "  /* ---------- 速记 ---------- */\n"
assert s.count(memo_marker) == 1
think_fn = r"""  /* ---------- 下一步（v3.0.0） ---------- */

  renderThink(body) {
    const idx = this.plugin._noteIndex || {};
    const now = Date.now();
    const th = thinkBundle(idx, now);
    const cfg = aiConfigOf(this.plugin.settings);
    const openHtml = th.open.length
      ? th.open.map(function (q) {
          return '<div class="kp-think-item" data-open-path="' + escapeHtml(q.path) + '">'
            + '<div class="kp-think-meta"><span class="kp-think-kind">' + (q.kind === 'todo' ? 'TODO' : '问题') + '</span>'
            + '<span>' + fmtInt(q.daysAgo) + ' 天前</span><span>' + escapeHtml(q.title) + '</span></div>'
            + '<div class="kp-think-text">' + escapeHtml(q.text) + '</div></div>';
        }).join('')
      : '<p class="kp-hint">没找到悬着的问题。笔记里以问号结尾的行、带 TODO / 待查 / 待补 的行会出现在这里。</p>';
    const draftHtml = th.drafts.length
      ? th.drafts.map(function (d) {
          return '<div class="kp-think-item" data-open-path="' + escapeHtml(d.path) + '">'
            + '<div class="kp-think-meta"><span>' + fmtInt(d.words) + ' 词</span><span>' + fmtInt(d.daysAgo) + ' 天前</span><span>' + escapeHtml(d.folder) + '</span></div>'
            + '<div class="kp-think-text">' + escapeHtml(d.title) + '</div></div>';
        }).join('')
      : '<p class="kp-hint">没有开了头没写完的草稿（1–120 词且超过两天没动）。</p>';
    const mom = th.momentum;
    const momHtml = (mom.rising.length || mom.falling.length)
      ? '<div class="kp-think-mom">'
        + (mom.rising.length ? '<div class="kp-think-line"><span>升温</span>' + mom.rising.map(function (r) {
            return '<span class="kp-think-chip is-up">#' + escapeHtml(r.tag) + ' ' + r.before + '→' + r.now + '</span>';
          }).join('') + '</div>' : '')
        + (mom.falling.length ? '<div class="kp-think-line"><span>降温</span>' + mom.falling.map(function (r) {
            return '<span class="kp-think-chip">#' + escapeHtml(r.tag) + ' ' + r.before + '→' + r.now + '</span>';
          }).join('') + '</div>' : '')
        + '<p class="kp-hint">近 ' + mom.windowDays + ' 天对比前 ' + mom.windowDays + ' 天，按「这段时间改过的笔记带没带这个标签」数。</p></div>'
      : '<p class="kp-hint">近 30 天和前 30 天比，标签热度没有明显变化。</p>';
    const qs = this._aiQuestions;
    const aiBlock = cfg.ready
      ? '<div class="kp-row-actions"><button class="kp-btn kp-btn-primary" data-act="ai-ask">问 AI：这周该问自己什么</button></div>'
        + (qs && qs.questions && qs.questions.length
          ? '<ol class="kp-ai-qs">' + qs.questions.map(function (q) { return '<li>' + escapeHtml(q) + '</li>'; }).join('') + '</ol>'
            + '<p class="kp-hint">' + escapeHtml((qs.model || '') + ' · ' + fmtInt(qs.ms || 0) + ' ms') + '</p>'
          : (qs && qs.error ? '<p class="kp-hint">' + escapeHtml(qs.error) + '</p>' : ''))
      : '<p class="kp-hint">想让它出几个问题？先到设置里填好 AI 接口（支持任何 OpenAI 兼容接口；没配就一直不联网）。</p>';
    body.innerHTML = ''
      + '<section class="kp-card kp-think">'
      + '  <h3>悬而未决的问题 <em>' + th.open.length + ' 条</em></h3>'
      + '  <p class="kp-hint">笔记里以问号结尾的行、带 TODO / 待查 / 待补 之类的行。点一条直接打开那篇笔记。</p>'
      + openHtml
      + '</section>'
      + '<section class="kp-card kp-think">'
      + '  <h3>开了头的草稿 <em>' + th.drafts.length + ' 篇</em></h3>'
      + '  <p class="kp-hint">1–120 词、至少两天没动过的笔记——写了开头就放下，最容易接上的就是它们。</p>'
      + draftHtml
      + '</section>'
      + '<section class="kp-card kp-think">'
      + '  <h3>标签热度变化 <em>近 ' + mom.windowDays + ' 天</em></h3>'
      + momHtml
      + '</section>'
      + '<section class="kp-card kp-ai">'
      + '  <h3>AI 提问 <em>只在你点按钮时发请求</em></h3>'
      + aiBlock
      + '</section>';
    const self = this;
    body.querySelectorAll('[data-open-path]').forEach(function (el) {
      el.addEventListener('click', function () {
        const p = el.getAttribute('data-open-path');
        if (p) self.openNote(p);
      });
    });
    const askBtn = body.querySelector('[data-act="ai-ask"]');
    if (askBtn) askBtn.addEventListener('click', async function () {
      askBtn.disabled = true;
      self._aiQuestions = null;
      self.renderBodyOnly();
      try {
        const r = await self.plugin.aiQuestions();
        self._aiQuestions = { questions: r.questions, text: r.text, model: r.model, ms: r.ms };
      } catch (e) {
        self._aiQuestions = { error: 'AI 请求失败：' + (e && e.message ? e.message : e) };
      }
      if (self.tab === 'think') self.renderBodyOnly();
    });
  }

"""
s = s.replace(memo_marker, think_fn + memo_marker, 1)

# ---------- 7) renderReview AI card ----------
rv_anchor = "      + '    <button class=\"kp-btn\" data-act=\"save-week\">写入库</button>'\n      + '  </div>'\n      + '</section>';\n"
assert s.count(rv_anchor) == 1, s.count(rv_anchor)
ai_card = r"""      + '<section class="kp-card kp-ai">'
      + '  <h3>AI 复盘 <em>自己带 key · 只在你点按钮时发请求</em></h3>'
      + (aiConfigOf(this.plugin.settings).ready
        ? '  <div class="kp-row-actions">'
          + '    <select class="kp-ai-select" data-ai="period"><option value="week">这一周</option><option value="month">近 30 天</option></select>'
          + '    <select class="kp-ai-select" data-ai="tone"><option value="plain">平实</option><option value="coach">教练</option><option value="sharp">尖锐</option></select>'
          + '    <label class="kp-ai-check"><input type="checkbox" data-ai="titles" checked> 带上笔记路径</label>'
          + '    <button class="kp-btn kp-btn-primary" data-act="ai-review">AI 复盘</button>'
          + '  </div>'
          + '  <p class="kp-hint">只会发送区间统计摘要（词数 / 活跃天 / 标签 / 改动最多的笔记路径，可选）到你配置的接口，不发正文。</p>'
        : '  <p class="kp-hint">先在「设置 → AI 复盘」里填好接口地址、模型名与 API Key（支持任何 OpenAI 兼容接口：DeepSeek / OpenAI / 本机 Ollama）。没配就一直不联网。</p>')
      + '  <div class="kp-ai-out" data-ai-out></div>'
      + '</section>';
"""
s = s.replace(rv_anchor, rv_anchor[:-2] + "\n" + ai_card, 1)

# bind AI review in renderReview (after save-week binding block ends)
bind_anchor = """    body.querySelector('[data-act="save-week"]').addEventListener('click', async function () {
      const path = await self.plugin.writeVaultFile('复盘/复盘-' + weekLabel(start) + '.md', md);
      new Notice('已写入 ' + path);
    });
"""
assert s.count(bind_anchor) == 1
ai_bind = r"""
    const aiBtn = body.querySelector('[data-act="ai-review"]');
    if (aiBtn) aiBtn.addEventListener('click', async function () {
      const periodSel = body.querySelector('[data-ai="period"]');
      const toneSel = body.querySelector('[data-ai="tone"]');
      const titleBox = body.querySelector('[data-ai="titles"]');
      const out = body.querySelector('[data-ai-out]');
      const period = periodSel ? periodSel.value : 'week';
      const tone = toneSel ? toneSel.value : 'plain';
      const withTitles = titleBox ? !!titleBox.checked : true;
      aiBtn.disabled = true;
      if (out) out.innerHTML = '<p class="kp-hint">正在请求 AI…</p>';
      try {
        const r = await self.plugin.aiReview(period, tone, withTitles);
        if (out) {
          out.innerHTML = '<pre class="kp-ai-text">' + escapeHtml(r.text) + '</pre>'
            + '<div class="kp-row-actions">'
            + '  <button class="kp-btn" data-ai-act="copy">复制</button>'
            + '  <button class="kp-btn" data-ai-act="save">写入库</button>'
            + '</div>'
            + '<p class="kp-hint">' + escapeHtml(String(r.model || '') + ' · ' + fmtInt(r.ms || 0) + ' ms') + '</p>';
          const copyB = out.querySelector('[data-ai-act="copy"]');
          if (copyB) copyB.addEventListener('click', async function () {
            try { await navigator.clipboard.writeText(r.text); new Notice('AI 复盘已复制'); } catch (e) { new Notice('复制失败：' + e.message); }
          });
          const saveB = out.querySelector('[data-ai-act="save"]');
          if (saveB) saveB.addEventListener('click', async function () {
            try { const path = await self.plugin.aiSaveReview(r.text, r.model); new Notice('已写入 ' + path); } catch (e) { new Notice('写入失败：' + e.message); }
          });
        }
      } catch (e) {
        if (out) out.innerHTML = '<p class="kp-hint">' + escapeHtml('AI 请求失败：' + (e && e.message ? e.message : e)) + '</p>';
      }
      aiBtn.disabled = false;
    });
"""
s = s.replace(bind_anchor, bind_anchor + ai_bind, 1)

# ---------- 8) plugin methods ----------
ap_anchor = "  applySettings() {\n    this.rescan(false).then(function () { this.refreshViews(); }.bind(this));\n  }\n"
assert s.count(ap_anchor) == 1
ai_methods = r"""
  /* ---- AI 复盘（v3.0.0，BYOK，默认不联网） ---- */

  aiChat(system, user) {
    const cfg = aiConfigOf(this.settings);
    if (!cfg.ready) return Promise.reject(new Error('还没配 AI 接口：到设置里填 baseUrl / model / apiKey'));
    const started = Date.now();
    return obsidian.requestUrl({
      url: cfg.baseUrl + '/chat/completions',
      method: 'POST',
      contentType: 'application/json',
      throw: false,
      headers: cfg.apiKey ? { Authorization: 'Bearer ' + cfg.apiKey } : {},
      body: JSON.stringify({
        model: cfg.model,
        temperature: 0.4,
        messages: [{ role: 'system', content: system }, { role: 'user', content: user }]
      })
    }).then(function (res) {
      const ms = Date.now() - started;
      if (res.status < 200 || res.status >= 300) {
        throw new Error('接口返回 ' + res.status + '：' + String(res.text || '').slice(0, 160));
      }
      let j = null;
      try { j = JSON.parse(res.text); } catch (e) { throw new Error('接口返回的不是 JSON'); }
      const text = j && j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content;
      if (!text) throw new Error('接口没有返回内容');
      return { text: String(text).trim(), model: String((j && j.model) || cfg.model), ms: ms };
    });
  }

  aiReview(period, tone, withTitles) {
    const st = aiPeriodStats(this.data.daily || {}, this._noteIndex || {}, period === 'month' ? 'month' : 'week', Date.now());
    const pr = aiReviewPrompt(st, { tone: tone, withTitles: withTitles !== false });
    return this.aiChat(pr.system, pr.user);
  }

  aiQuestions() {
    const th = thinkBundle(this._noteIndex || {}, Date.now());
    const pr = aiQuestionsPrompt(th);
    return this.aiChat(pr.system, pr.user).then(function (r) {
      return { questions: aiParseQuestions(r.text), text: r.text, model: r.model, ms: r.ms };
    });
  }

  aiSaveReview(text, model) {
    const now = new Date();
    const stamp = dayKeyOf(now.getTime()) + '-' + pad2(now.getHours()) + pad2(now.getMinutes());
    const md = '# AI 复盘 · ' + dayKeyOf(now.getTime()) + '\n\n' + String(text || '') + '\n\n'
      + '> 由 Pulsewright 调用 ' + (model || 'AI') + ' 生成，输入只有本地统计摘要。\n';
    return this.writeVaultFile('复盘/AI复盘-' + stamp + '.md', md);
  }
"""
s = s.replace(ap_anchor, ap_anchor + ai_methods, 1)

# ---------- 9) commands ----------
cmd_anchor = """    this.addCommand({
      id: 'insight',
      name: '打开洞察',
"""
assert s.count(cmd_anchor) == 1
new_cmds = """    this.addCommand({
      id: 'think',
      name: '打开下一步',
      callback: function () {
        this.activateView().then(function (leaf) {
          const v = leaf && leaf.view;
          if (!v) return;
          v.tab = 'think';
          if (typeof v.render === 'function') v.render();
        });
      }.bind(this)
    });

    this.addCommand({
      id: 'ai-review',
      name: 'AI 复盘（打开复盘页）',
      callback: function () {
        this.activateView().then(function (leaf) {
          const v = leaf && leaf.view;
          if (!v) return;
          v.tab = 'review';
          if (typeof v.render === 'function') v.render();
        });
      }.bind(this)
    });

"""
s = s.replace(cmd_anchor, new_cmds + cmd_anchor, 1)

# ---------- 10) settings tab AI section ----------
set_anchor = "    new Setting(containerEl)\n      .setName('导出')\n      .addButton(function (b) {\n        b.setButtonText('CSV')"
assert s.count(set_anchor) == 1
ai_settings = r"""    containerEl.createEl('h3', { text: 'AI 复盘（可选，默认关闭）' });

    new Setting(containerEl)
      .setName('AI 接口地址（OpenAI 兼容）')
      .setDesc('例如 https://api.deepseek.com/v1 、https://api.openai.com/v1 、http://127.0.0.1:11434/v1。三项都留空 = 不启用 AI。')
      .addText(function (t) {
        t.setPlaceholder('https://api.deepseek.com/v1');
        t.setValue((this.plugin.settings.ai && this.plugin.settings.ai.baseUrl) || '');
        t.onChange(async function (v) {
          this.plugin.settings.ai = Object.assign({ baseUrl: '', model: '', apiKey: '' }, this.plugin.settings.ai, { baseUrl: v.trim() });
          await this.plugin.saveSettings();
        }.bind(this));
      }.bind(this));

    new Setting(containerEl)
      .setName('AI 模型名')
      .setDesc('例如 deepseek-chat / gpt-4o-mini / qwen2.5:7b。')
      .addText(function (t) {
        t.setPlaceholder('deepseek-chat');
        t.setValue((this.plugin.settings.ai && this.plugin.settings.ai.model) || '');
        t.onChange(async function (v) {
          this.plugin.settings.ai = Object.assign({ baseUrl: '', model: '', apiKey: '' }, this.plugin.settings.ai, { model: v.trim() });
          await this.plugin.saveSettings();
        }.bind(this));
      }.bind(this));

    new Setting(containerEl)
      .setName('AI API Key')
      .setDesc('只存在本机插件的 data.json 里；只有你点「AI 复盘 / 问 AI」时才会用到。同步库时不要把 .obsidian/plugins/pulsewright/data.json 分享出去。')
      .addText(function (t) {
        t.inputEl.type = 'password';
        t.setPlaceholder('sk-…');
        t.setValue((this.plugin.settings.ai && this.plugin.settings.ai.apiKey) || '');
        t.onChange(async function (v) {
          this.plugin.settings.ai = Object.assign({ baseUrl: '', model: '', apiKey: '' }, this.plugin.settings.ai, { apiKey: v.trim() });
          await this.plugin.saveSettings();
        }.bind(this));
      }.bind(this));

"""
s = s.replace(set_anchor, ai_settings + set_anchor, 1)

open(P, 'w', encoding='utf-8', newline='').write(s.replace('\n', crlf and '\r\n' or '\n'))
print('patch_obs main.js ok, crlf=', crlf)

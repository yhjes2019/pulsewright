css_add = r"""
/* ---------- v3.0.0：下一步（think）+ AI 复盘 ---------- */
.kp-think-item {
  padding: 8px 10px;
  margin-top: 6px;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(255, 255, 255, 0.03);
  cursor: pointer;
}

.kp-think-item:hover {
  background: rgba(255, 255, 255, 0.07);
}

.kp-think-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 11px;
  color: var(--text-muted);
}

.kp-think-kind {
  color: var(--kp-accent, #7c9cff);
  font-weight: 600;
}

.kp-think-text {
  margin-top: 3px;
  font-size: 13px;
  line-height: 1.55;
  color: var(--text-normal);
  word-break: break-word;
}

.kp-think-mom {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.kp-think-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-size: 12px;
}

.kp-think-chip {
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.06);
  color: var(--text-muted);
  font-size: 12px;
}

.kp-think-chip.is-up {
  color: var(--kp-accent-2, #4ecdc4);
  background: rgba(78, 205, 196, 0.12);
}

.kp-ai-select {
  font: inherit;
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 6px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: rgba(20, 22, 28, 0.6);
  color: var(--text-normal);
}

.kp-ai-check {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  color: var(--text-muted);
}

.kp-ai-text {
  white-space: pre-wrap;
  word-break: break-word;
  margin: 10px 0 6px;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(255, 255, 255, 0.03);
  font: inherit;
  font-size: 13px;
  line-height: 1.65;
  color: var(--text-normal);
}

.kp-ai-qs {
  margin: 10px 0 4px;
  padding-left: 20px;
  line-height: 1.8;
  font-size: 13px;
}
"""

with open('src/styles.css', 'a', encoding='utf-8', newline='') as f:
    f.write(css_add)

# ---- tests ----
TP = 'tests/kp_test.js'
t = open(TP, encoding='utf-8', newline='').read()
crlf = '\r\n' in t
t = t.replace('\r\n', '\n')

# add requestUrl stub to fakeObsidian
old = "const fakeObsidian = {\n  Plugin: FakePlugin,"
assert old in t
t = t.replace(old, "const fakeObsidian = {\n  requestUrl: async (opts) => ({\n    status: 200,\n    text: JSON.stringify({ model: 'fake-model', choices: [{ message: { content: '本周你写了三次，节奏偏松。\\n- 依据一\\n- 依据二\\n动作：明天先写十行。' } }] }),\n    _opts: opts,\n  }),\n  Plugin: FakePlugin,", 1)

# FakeSetting: add missing methods used in settings tab
old_fs = "  addDropdown() { return this; }\n  setHeading() { return this; }"
assert old_fs in t
t = t.replace(old_fs, "  addDropdown() { return this; }\n  addTextArea() { return this; }\n  addToggle() { return this; }\n  setHeading() { return this; }", 1)

anchor = "  console.log('\\n===== RESULT =====');"
assert anchor in t
tests = r"""
  // ---------- 3.0.0：下一步（think） ----------
  {
    const DAY = 86400000;
    const now = Date.UTC(2026, 11, 20, 12, 0, 0);
    const idx = {
      'a/one.md': { title: 'one', words: 50, mtime: now - 5 * DAY, tags: ['钢琴'], body: '这一段话里藏着一个问题吗？\n今天天气不错啊朋友们\n- [ ] TODO: 查一下巴赫的平均律\n> 引用里的问号不算？' },
      'b/two.md': { title: 'two', words: 300, mtime: now - 1 * DAY, tags: ['钢琴', '论文'], body: '正常的一段正文，没有问题' },
      'c/three.md': { title: 'three', words: 20, mtime: now - 10 * DAY, tags: ['论文'], body: '太短了但也算草稿' }
    };
    const open = P.thinkOpen(idx, now);
    ok('thinkOpen 抓到问句与 TODO', open.length === 2, JSON.stringify(open.map(x => x.text)));
    ok('thinkOpen 不把引用行算进去', open.every(x => x.text.indexOf('引用') < 0), JSON.stringify(open));
    ok('thinkOpen 带 kind', open.some(x => x.kind === 'todo') && open.some(x => x.kind === 'question'));
    ok('thinkOpen 按天数排序', open[0].daysAgo <= open[1].daysAgo);

    const drafts = P.thinkDrafts(idx, now);
    ok('thinkDrafts 只收 1~120 词且超过两天', drafts.length === 2 && drafts.every(d => d.words >= 1 && d.words <= 120 && d.daysAgo >= 2), JSON.stringify(drafts));
    ok('thinkDrafts 带 folder', drafts.some(d => d.folder === 'a') && drafts.some(d => d.folder === 'c'));

    const mom = P.thinkMomentum(idx, now, 30);
    ok('thinkMomentum 近 30 天升温标签', mom.rising.length >= 1 && mom.rising.some(r => r.tag === '钢琴' && r.now >= 2), JSON.stringify(mom.rising));
    ok('thinkMomentum windowDays', mom.windowDays === 30);

    const bundle = P.thinkBundle(idx, now);
    ok('thinkBundle 三清单齐全', Array.isArray(bundle.open) && Array.isArray(bundle.drafts) && bundle.momentum && bundle.generatedAt === now);
    ok('thinkBundle 空索引不抛', (() => { try { const b = P.thinkBundle({}, now); return b.open.length === 0 && b.drafts.length === 0; } catch (e) { return false; } })());
  }

  // ---------- 3.0.0：AI 复盘（BYOK，默认关闭） ----------
  {
    ok('aiConfigOf 空设置不 ready', P.aiConfigOf({}).ready === false);
    ok('aiConfigOf 空设置不 ready（null）', P.aiConfigOf(null).ready === false);
    const local = P.aiConfigOf({ ai: { baseUrl: 'http://127.0.0.1:11434/v1/', model: 'qwen2.5:7b', apiKey: '' } });
    ok('aiConfigOf 本机地址免 key 也 ready', local.ready === true && local.isLocal === true, JSON.stringify(local));
    ok('aiConfigOf 去掉尾部斜杠', local.baseUrl === 'http://127.0.0.1:11434/v1', local.baseUrl);
    const remote = P.aiConfigOf({ ai: { baseUrl: 'https://api.deepseek.com/v1', model: 'deepseek-chat', apiKey: '' } });
    ok('aiConfigOf 远程无 key 不 ready', remote.ready === false && remote.hasKey === false);
    const okCfg = P.aiConfigOf({ ai: { baseUrl: 'https://api.deepseek.com/v1', model: 'deepseek-chat', apiKey: 'sk-test' } });
    ok('aiConfigOf 远程有 key ready', okCfg.ready === true && okCfg.hasKey === true);
    ok('AI_PRESETS 有四个', Array.isArray(P.AI_PRESETS) && P.AI_PRESETS.length === 4 && P.AI_PRESETS.some(p => p.id === 'deepseek'));

    const stats = P.aiPeriodStats({}, {}, 'week', Date.UTC(2026, 11, 20));
    ok('aiPeriodStats 返回区间', stats.days === 7 && /^\d{4}-\d{2}-\d{2}$/.test(stats.startKey) && /^\d{4}-\d{2}-\d{2}$/.test(stats.endKey), JSON.stringify(stats));
    const mstats = P.aiPeriodStats({}, {}, 'month', Date.UTC(2026, 11, 20));
    ok('aiPeriodStats month 30 天', mstats.days === 30);

    // 构造 7 天 daily 与 noteIndex 验算
    const D = 86400000;
    const now2 = Date.UTC(2026, 11, 20, 12);
    const daily2 = {};
    for (let i = 0; i < 10; i++) {
      const d = new Date(now2 - i * D);
      const k = d.getUTCFullYear() + '-' + String(d.getUTCMonth() + 1).padStart(2, '0') + '-' + String(d.getUTCDate()).padStart(2, '0');
      daily2[k] = { score: 10, words: 200, notes: 1, links: 2, revisions: 1, focusSec: 60, active: true };
    }
    const idx2 = { 'x/a.md': { title: 'a', words: 100, mtime: now2 - 1 * D, tags: ['钢琴'] } };
    const st2 = P.aiPeriodStats(daily2, idx2, 'week', now2);
    ok('aiPeriodStats 汇总词数', st2.words > 0 && st2.score > 0, JSON.stringify(st2));
    ok('aiPeriodStats 带标签', st2.tags.length === 1 && st2.tags[0].tag === '钢琴');
    ok('aiPeriodStats 带改动笔记', st2.changed.length === 1 && st2.changed[0].path === 'x/a.md');

    const pr1 = P.aiReviewPrompt(st2, { tone: 'coach', withTitles: true });
    ok('aiReviewPrompt 有 system 与 user', typeof pr1.system === 'string' && typeof pr1.user === 'string' && pr1.system.length > 10 && pr1.user.length > 10);
    ok('aiReviewPrompt 带区间与数字', pr1.user.indexOf(st2.startKey) >= 0 && pr1.user.indexOf(String(st2.score)) >= 0, pr1.user);
    ok('aiReviewPrompt 带笔记路径（默认）', pr1.user.indexOf('x/a') >= 0, pr1.user);
    ok('aiReviewPrompt 语气进 system', pr1.system.indexOf('教练') >= 0, pr1.system);
    const pr2 = P.aiReviewPrompt(st2, { tone: 'plain', withTitles: false });
    ok('aiReviewPrompt 不带标题时不发路径', pr2.user.indexOf('x/a') < 0, pr2.user);
    const pr3 = P.aiReviewPrompt(st2, { tone: 'sharp' });
    ok('aiReviewPrompt sharp 语气', pr3.system.indexOf('尖锐') >= 0);

    const th2 = P.thinkBundle({ 'y/b.md': { title: 'b', words: 30, mtime: now2, tags: [], body: '要不要换一种写法？' } }, now2);
    const qp = P.aiQuestionsPrompt(th2);
    ok('aiQuestionsPrompt 带问题', qp.user.indexOf('要不要换一种写法') >= 0, qp.user);
    ok('aiQuestionsPrompt 带草稿', qp.user.indexOf('b（30 词）') >= 0, qp.user);

    ok('aiParseQuestions 去编号', JSON.stringify(P.aiParseQuestions('1. 第一个问题？\n- 第二个问题\n\n2、第三个')) === JSON.stringify(['第一个问题？', '第二个问题', '第三个']), JSON.stringify(P.aiParseQuestions('1. 第一个问题？\n- 第二个问题\n\n2、第三个')));
    ok('aiParseQuestions 最多 6 条', P.aiParseQuestions('a\nb\nc\nd\ne\nf\ng\nh').length === 6);
    ok('aiParseQuestions 空文本', P.aiParseQuestions('').length === 0 && P.aiParseQuestions(null).length === 0);

    // 走一遍 plugin.aiChat（requestUrl 已被 fake）
    plugin.settings.ai = { baseUrl: 'http://127.0.0.1:9/v1', model: 'fake-model', apiKey: '' };
    ok('插件默认未配 AI 时不 ready', P.aiConfigOf({ ai: P.DEFAULT_SETTINGS.ai }).ready === false);
    const aiRes = await plugin.aiChat('sys', 'user');
    ok('aiChat 解析 choices 文本', aiRes.text.indexOf('本周你写了三次') >= 0, JSON.stringify(aiRes));
    ok('aiChat 返回 model 与 ms', aiRes.model === 'fake-model' && typeof aiRes.ms === 'number');
    // 未配：应拒绝
    plugin.settings.ai = { baseUrl: '', model: '', apiKey: '' };
    let aiErr = null;
    try { await plugin.aiChat('s', 'u'); } catch (e) { aiErr = e; }
    ok('未配 AI 时 aiChat 拒绝', !!aiErr && /还没配 AI 接口/.test(aiErr.message), aiErr && aiErr.message);
    // 设置项里有 ai
    ok('DEFAULT_SETTINGS 带 ai 空配置', P.DEFAULT_SETTINGS.ai && P.DEFAULT_SETTINGS.ai.baseUrl === '' && P.DEFAULT_SETTINGS.ai.apiKey === '');
  }
"""
t = t.replace(anchor, tests + "\n" + anchor, 1)
open(TP, 'w', encoding='utf-8', newline='').write(t.replace('\n', crlf and '\r\n' or '\n'))
print('tests+css patched')

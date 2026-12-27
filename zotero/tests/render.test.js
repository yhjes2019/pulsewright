/*
 * Pulsewright for Zotero — render smoke test.
 *
 * sixpane.js is written against a XUL document, so it cannot run under plain
 * Node without a DOM. This file supplies the smallest DOM that the render path
 * actually touches, then renders one item against a three-item pool and checks
 * the output as text. It does not replace a real Zotero run: layout, themes and
 * the popup host are all out of scope. It does catch the failure mode that has
 * bitten this file before — a section throwing halfway and leaving the pane
 * blank behind a swallowed exception.
 */
'use strict';

var path = require('path');
var fs = require('fs');

/* ------------------------------------------------------------------ DOM */

function Node(tag, doc) {
  this.tagName = String(tag || '').toUpperCase();
  this.nodeName = this.tagName;
  this.ownerDocument = doc;
  this.childNodes = [];
  this.attributes = {};
  this.style = {};
  this._text = '';
  this.className = '';
  this.parentNode = null;
  this.type = '';
  this.value = '';
  this.disabled = false;
  this.scrollTop = 0;
}

// Real DOM textContent replaces every child. The render path relies on that
// (`cell.textContent = n` then `appendChild`), so a plain property would
// silently drop the numbers.
Object.defineProperty(Node.prototype, 'textContent', {
  get: function () {
    if (this.tagName === '#TEXT') return this._text;
    var out = '';
    for (var i = 0; i < this.childNodes.length; i++) out += this.childNodes[i].textContent;
    return out;
  },
  set: function (v) {
    this.childNodes = [];
    this._text = '';
    if (v === '' || v == null) return;
    if (this.tagName === '#TEXT') { this._text = String(v); return; }
    var t = this.ownerDocument.createTextNode(v);
    t.parentNode = this;
    this.childNodes.push(t);
  }
});

Node.prototype.appendChild = function (n) {
  if (!n) throw new Error('appendChild(undefined) on <' + this.tagName.toLowerCase() + '>');
  if (n.parentNode) n.parentNode.removeChild(n);
  n.parentNode = this;
  this.childNodes.push(n);
  return n;
};
Node.prototype.removeChild = function (n) {
  var i = this.childNodes.indexOf(n);
  if (i >= 0) this.childNodes.splice(i, 1);
  n.parentNode = null;
  return n;
};
Node.prototype.setAttribute = function (k, v) {
  this.attributes[k] = String(v);
  if (k === 'style') this._style = String(v);
  if (k === 'class') this.className = String(v);
};
Node.prototype.getAttribute = function (k) {
  return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : null;
};
Node.prototype.removeAttribute = function (k) { delete this.attributes[k]; };
Node.prototype.addEventListener = function () {};
Node.prototype.removeEventListener = function () {};
Node.prototype.classList = null;
Node.prototype.getBoundingClientRect = function () {
  return { top: 0, left: 0, width: 0, height: 0, right: 0, bottom: 0 };
};

function classListOf(node) {
  return {
    add: function (c) {
      var set = node.className ? node.className.split(/\s+/) : [];
      if (set.indexOf(c) < 0) set.push(c);
      node.className = set.join(' ');
    },
    remove: function (c) {
      node.className = (node.className || '').split(/\s+/).filter(function (x) { return x && x !== c; }).join(' ');
    },
    contains: function (c) {
      return (node.className || '').split(/\s+/).indexOf(c) >= 0;
    },
    toggle: function (c) {
      if (this.contains(c)) { this.remove(c); return false; }
      this.add(c);
      return true;
    }
  };
}

function textOf(node) {
  return node ? node.textContent : '';
}

// Single compound selector: tag, .class, #id, or any combination of them.
function matchOne(node, sel) {
  var m = /^([A-Za-z][A-Za-z0-9-]*)?((?:[.#][A-Za-z0-9_-]+)*)$/.exec(sel);
  if (!m) throw new Error('unsupported selector in smoke test: ' + sel);
  if (m[1] && node.tagName !== m[1].toUpperCase()) return false;
  var rest = m[2] || '';
  var bits = rest.match(/[.#][A-Za-z0-9_-]+/g) || [];
  for (var i = 0; i < bits.length; i++) {
    var b = bits[i];
    if (b.charAt(0) === '.') {
      if ((node.className || '').split(/\s+/).indexOf(b.slice(1)) < 0) return false;
    } else if (node.attributes.id !== b.slice(1)) {
      return false;
    }
  }
  return true;
}

function matches(node, sel) {
  sel = String(sel || '').trim();
  if (!sel || !node) return false;
  // descendant combinator, right to left
  var parts = sel.split(/\s+/);
  if (parts.length > 1) {
    if (!matchOne(node, parts[parts.length - 1])) return false;
    var p = node.parentNode;
    var i = parts.length - 2;
    while (p && i >= 0) {
      if (matchOne(p, parts[i])) i -= 1;
      p = p.parentNode;
    }
    return i < 0;
  }
  return matchOne(node, sel);
}

function walk(node, fn) {
  for (var i = 0; i < node.childNodes.length; i++) {
    fn(node.childNodes[i]);
    walk(node.childNodes[i], fn);
  }
}

Node.prototype.querySelector = function (sel) {
  var hit = null;
  walk(this, function (n) { if (!hit && matches(n, sel)) hit = n; });
  return hit;
};
Node.prototype.querySelectorAll = function (sel) {
  var out = [];
  walk(this, function (n) { if (matches(n, sel)) out.push(n); });
  return out;
};

function Document() {
  this.documentElement = new Node('window', this);
  this.head = new Node('head', this);
  this.body = new Node('body', this);
  this.documentElement.appendChild(this.head);
  this.documentElement.appendChild(this.body);
  this.l10n = { addResourceIds: function () {} };
}
Document.prototype.createElement = function (tag) {
  var n = new Node(tag, this);
  n.classList = classListOf(n);
  return n;
};
Document.prototype.createElementNS = function (ns, tag) { return this.createElement(tag); };
Document.prototype.createXULElement = function (tag) { return this.createElement(tag); };
Document.prototype.createTextNode = function (t) {
  var n = new Node('#text', this);
  n._text = String(t);
  return n;
};
Document.prototype.getElementById = function (id) {
  var hit = null;
  walk(this.documentElement, function (n) { if (!hit && n.attributes.id === id) hit = n; });
  return hit;
};

/* --------------------------------------------------------------- Zotero */

function makeItem(over) {
  var it = {
    id: over.id,
    key: 'K' + over.id,
    libraryID: 1,
    itemType: over.itemType || 'journalArticle',
    dateAdded: over.dateAdded || '2026-10-02 10:00:00',
    isRegularItem: function () { return true; },
    getField: function (f) { return over.fields && over.fields[f] ? over.fields[f] : ''; },
    getTags: function () { return (over.tags || []).map(function (t) { return { tag: t }; }); },
    numAttachments: function () { return (over.attachments || []).length; },
    getAttachments: function () { return over.attachments || []; },
    getNotes: function () { return over.notes || []; },
    getCollections: function () { return over.collections || []; }
  };
  return it;
}

var noteHtml = null;
var noteObj = {
  getNote: function () { return noteHtml || ''; },
  setNote: function (v) { noteHtml = v; },
  saveTx: function () { return Promise.resolve(noteObj); }
};

var ITEMS = {
  1: makeItem({
    id: 1,
    fields: {
      title: '刻意练习在钢琴教学中的作用',
      abstractNote: '本文讨论刻意练习的四个特征在钢琴教学中的应用，并给出可操作的训练设计。',
      publicationTitle: '音乐教育研究',
      date: '2024-06-01',
      DOI: '10.1234/pw.2024.001'
    },
    tags: ['刻意练习', '钢琴教学'],
    attachments: [11],
    notes: [21]
  }),
  2: makeItem({
    id: 2,
    fields: {
      title: 'Deliberate Practice and the Acquisition of Expert Performance',
      abstractNote: 'A review of deliberate practice research across domains.',
      publicationTitle: 'Psychological Review',
      date: '2021-03-01',
      DOI: '10.1234/pw.2021.002'
    },
    tags: ['刻意练习'],
    attachments: [12]
  }),
  3: makeItem({
    id: 3,
    fields: {
      title: '钢琴演奏中的记忆策略',
      abstractNote: '',
      publicationTitle: '中央音乐学院学报',
      date: '2019-09-01'
    },
    tags: ['记忆'],
    attachments: []
  })
};

global.Zotero = {
  debug: function () {},
  logError: function (e) { throw e; },
  getMainWindow: function () { return null; },
  getActiveZoteroPane: function () { return null; },
  Libraries: { userLibraryID: 1 },
  Items: {
    get: function (id) {
      if (ITEMS[id]) return ITEMS[id];
      if (id === 11 || id === 12) {
        return {
          isFileAttachment: function () { return true; },
          getAnnotations: function () {
            return id === 11
              ? [{ annotationPosition: '{"pageIndex":0}', annotationComment: '这里可以照做', annotationColor: '#ffd400', annotationType: 'highlight' },
                 { annotationPosition: '{"pageIndex":3}', annotationComment: '', annotationColor: '#ff6666', annotationType: 'highlight' }]
              : [];
          }
        };
      }
      if (id === 21) return noteObj;
      return null;
    }
  },
  Collections: { get: function () { return null; } },
  Prefs: { get: function () { return ''; }, set: function () {} },
  Notifier: { registerObserver: function () { return 1; }, unregisterObserver: function () {} },
  MenuManager: { registerMenu: function () {}, unregisterMenu: function () {} },
  Utilities: { },
  Item: function () { return { setNote: function () {}, saveTx: function () { return Promise.resolve(); } }; }
};

/* ------------------------------------------------------------- harness */

var corePath = path.join(__dirname, '..', 'content', 'scripts', 'core.js');
var sixPath = path.join(__dirname, '..', 'content', 'scripts', 'sixpane.js');

var PWCore = require(corePath);
var src = fs.readFileSync(sixPath, 'utf8');
// sixpane.js is an IIFE assigned to a var; eval it in this scope so the
// exported object is reachable, exactly as loadSubScript would.
var PulsewrightSix = new Function(src + '\nreturn PulsewrightSix;')();
// sixpane keeps its core reference in a closure that register() fills in.
// Without this call every section throws on `core.something`.
PulsewrightSix.register('pulsewright@luo.dev', PWCore, { version: '2.0.0' });

var pass = 0;
var fail = 0;
function ok(name, cond, detail) {
  if (cond) { pass++; return; }
  fail++;
  console.log('FAIL ' + name + (detail === undefined ? '' : ' :: ' + detail));
}
function eq(name, got, want) {
  if (got === want) { pass++; return; }
  fail++;
  console.log('FAIL ' + name + ' :: got ' + JSON.stringify(got) + ' want ' + JSON.stringify(want));
}

/* ---- pool ---- */
var metas = [1, 2, 3].map(function (id) { return PulsewrightSix._metaOf(ITEMS[id]); });
var docs = PWCore.buildDocs(metas);
var index = new Map();
metas.forEach(function (m, i) { index.set(String(m.id), i); });
var pool = { libID: 1, at: Date.now(), metas: metas, docs: docs, index: index, ready: true };

/* ---- render ---- */
noteHtml = PWCore.sixNoteHtml('因为课上讲了刻意练习，想看看有没有实证。', '');
var doc = new Document();
var root = doc.createElement('div');
root.className = 'pw-root';
doc.body.appendChild(root);

var err = null;
try {
  PulsewrightSix._renderItem(doc, root, ITEMS[1], pool);
} catch (e) {
  err = e;
}
eq('render does not throw', err && err.message, null);

var text = textOf(root);
var secs = root.querySelectorAll('.pw-sec');
eq('nine sections render', secs.length, 9);

/* section 1..6 keep their headings */
['这本文献讲了什么', '我为什么选它', '库里有相关的吗', '有没有更优解', '读完还有哪些问题', '下一本该读什么'].forEach(function (t) {
  ok('heading present: ' + t, text.indexOf(t) >= 0);
});

/* section 7 — the library profile added in 2.0.0 */
ok('section 7 heading', text.indexOf('这个库的整体画像') >= 0);
ok('section 7 shows the entry count', /3\s*条目/.test(text), text.slice(0, 40));
ok('section 7 shows the readable count', /2\s*可读/.test(text), text.match(/\d+\s*可读/) ? 'ok' : 'missing');
ok('section 7 shows missing abstracts', /1\s*缺摘要/.test(text));
ok('section 7 shows the month histogram', root.querySelector('.pw-hist') !== null);
ok('section 7 histogram has bars', root.querySelectorAll('.pw-hist i').length > 0);
ok('section 7 marks the peak month', root.querySelector('.pw-hist i.pw-peak') !== null);
ok('section 7 shows the tag profile', root.querySelector('.pw-chips') !== null);
ok('section 7 lists a top tag', text.indexOf('刻意练习 · 2') >= 0);
ok('section 7 names the gap', text.indexOf('待补：') >= 0);

/* section 4 comparison table exists when there is a neighbour */
ok('comparison table renders', root.querySelector('.pw-tbl') !== null);
ok('comparison table has rows', root.querySelectorAll('.pw-tbl tr').length > 3);

/* progress bar — the function that used to be missing */
// The bar lives in openPanel's own row, not in renderItem's root, so assert
// the wiring at source level instead of looking for it inside the sections.
ok('panel bar builds a progress bar', /prog\.className = 'pw-prog'/.test(src));
ok('panel bar starts the counter at 0/7', /'pw-prog-n', '0\/7'/.test(src));
ok('renderItem refreshes the counter', /updateProgress\(card, cur, pool\);/.test(src));
var p = PulsewrightSix._progressOf(ITEMS[1], pool);
eq('progress counts seven steps', p.total, 7);
ok('progress has the saved answer', p.hasWhy === true);
ok('progress counts annotations', p.ann, 2);
ok('progress finds neighbours', p.related > 0);

/* the pane must never show a swallowed exception */
ok('no render error text', text.indexOf('渲染出错') < 0);
ok('no undefined leaked into the pane', text.indexOf('undefined') < 0);
ok('no NaN leaked into the pane', text.indexOf('NaN') < 0);
ok('no [object Object] leaked into the pane', text.indexOf('[object Object]') < 0);

/* empty pool must degrade, not throw */
var doc2 = new Document();
var root2 = doc2.createElement('div');
var err2 = null;
try {
  PulsewrightSix._renderItem(doc2, root2, ITEMS[3], { libID: 1, at: 0, metas: [], docs: [], index: new Map(), ready: false });
} catch (e) { err2 = e; }
eq('render with an empty pool does not throw', err2 && err2.message, null);
var text2 = textOf(root2);
ok('empty pool still renders all sections', root2.querySelectorAll('.pw-sec').length === 9);
ok('empty pool says the library is empty', text2.indexOf('库里还没有可统计的文献') >= 0);
ok('empty pool says there is nothing to compare', text2.indexOf('库里没有可比的条目') >= 0);


/* 3.0.0 — the AI follow-up block and the reading queue */
ok('AI follow-up button exists', text.indexOf('AI 追问') >= 0);
ok('AI config button exists', text.indexOf('AI 接口') >= 0);
ok('AI is off until configured', text.indexOf('未配置') >= 0);
eq('AI config has three inputs', root.querySelectorAll('.pw-ai-in').length, 3);
ok('AI output area exists', root.querySelector('.pw-ai-out') !== null);
ok('AI config panel exists', root.querySelector('.pw-ai-cfg') !== null);
ok('queue heading present', text.indexOf('接下来读什么') >= 0);
ok('queue marks a half-answered item', text.indexOf('半答') >= 0);
ok('queue marks untouched items', text.indexOf('未开始') >= 0);
ok('queue counts finished items', /0\/3\s*已答完/.test(text), text.match(/\d+\/\d+\s*已答完/) ? 'ok' : 'missing');
ok('queue skips the current item', root.querySelectorAll('.pw-sec')[8].textContent.indexOf('刻意练习在钢琴教学中的作用') < 0);

/* libraryProfile agrees with what the pane printed */
var lp = PWCore.libraryProfile(metas, { tags: 8, months: 12 });
eq('libraryProfile total matches pool', lp.total, 3);
eq('libraryProfile readable excludes the one without a PDF', lp.readable, 2);
eq('libraryProfile missing abstracts', lp.noAbstract, 1);

console.log('\npass ' + pass + '  fail ' + fail);
process.exit(fail ? 1 : 0);

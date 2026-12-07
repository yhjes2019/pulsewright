'use strict';

// 构建 Pulsewright 的两种分发包：
//   - pulsewright-<v>.zip     Obsidian 插件三件套（main.js / manifest.json / styles.css）
//   - Pulsewright-Setup-<v>.exe   Windows 单文件安装器（C# WinForms，内嵌上面三个文件）
//
// 安装器源码在 scripts/setup/Installer.cs，用系统自带的 csc.exe 编译，
// 不依赖 Inno Setup / .NET SDK / 任何 npm 包。
//
// 用法：node scripts/package.js          写完 dist/ 后打包
//       node scripts/package.js --zip    只打 zip

const fs = require('fs');
const path = require('path');
const zlib = require('zlib');
const { execFileSync } = require('child_process');

const ROOT = path.join(__dirname, '..');
const DIST = path.join(ROOT, 'dist');
const ZIP_ONLY = process.argv.includes('--zip');

const pkg = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf8'));
const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'manifest.json'), 'utf8'));
const VERSION = pkg.version;

if (manifest.version !== VERSION) {
  console.error('版本不一致：manifest.json ' + manifest.version + ' ≠ package.json ' + VERSION);
  process.exit(1);
}

const PAYLOAD = ['main.js', 'manifest.json', 'styles.css'];
for (const name of PAYLOAD) {
  if (!fs.existsSync(path.join(DIST, name))) {
    console.error('dist/ 缺 ' + name + '，先跑 npm run build');
    process.exit(1);
  }
}

// ---- 最小 zip（固定时间戳，字节可复现） ----
const CRC = (() => {
  const t = new Int32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c;
  }
  return t;
})();

function crc32(buf) {
  let c = -1;
  for (let i = 0; i < buf.length; i++) c = CRC[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return (c ^ -1) >>> 0;
}

function makeZip(entries) {
  const locals = [];
  const centrals = [];
  let offset = 0;

  for (const e of entries) {
    const nameBuf = Buffer.from(e.name.replace(/\\/g, '/'), 'utf8');
    // 非 ASCII 文件名必须置 general purpose bit 11（UTF-8），否则解压工具按 cp437 解出乱码
    const flags = /[^\x20-\x7e]/.test(e.name) ? 0x800 : 0;
    const raw = e.data;
    const deflated = zlib.deflateRawSync(raw, { level: 9 });
    const body = deflated.length < raw.length ? deflated : raw;
    const method = body === raw ? 0 : 8;
    const crc = crc32(raw);

    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0);
    local.writeUInt16LE(20, 4);
    local.writeUInt16LE(flags, 6);
    local.writeUInt16LE(method, 8);
    local.writeUInt16LE(0, 10);
    local.writeUInt16LE(((2026 - 1980) << 9) | 33, 12);
    local.writeUInt32LE(crc, 14);
    local.writeUInt32LE(body.length, 18);
    local.writeUInt32LE(raw.length, 22);
    local.writeUInt16LE(nameBuf.length, 26);
    locals.push(local, nameBuf, body);

    const central = Buffer.alloc(46);
    central.writeUInt32LE(0x02014b50, 0);
    central.writeUInt16LE(20, 4);
    central.writeUInt16LE(20, 6);
    central.writeUInt16LE(flags, 8);
    central.writeUInt16LE(method, 10);
    central.writeUInt16LE(0, 12);
    central.writeUInt16LE(((2026 - 1980) << 9) | 33, 14);
    central.writeUInt32LE(crc, 16);
    central.writeUInt32LE(body.length, 20);
    central.writeUInt32LE(raw.length, 24);
    central.writeUInt16LE(nameBuf.length, 28);
    central.writeUInt32LE(offset, 42);
    centrals.push(central, nameBuf);

    offset += local.length + nameBuf.length + body.length;
  }

  const centralBuf = Buffer.concat(centrals);
  const eocd = Buffer.alloc(22);
  eocd.writeUInt32LE(0x06054b50, 0);
  eocd.writeUInt16LE(entries.length, 8);
  eocd.writeUInt16LE(entries.length, 10);
  eocd.writeUInt32LE(centralBuf.length, 12);
  eocd.writeUInt32LE(offset, 16);
  return Buffer.concat([...locals, centralBuf, eocd]);
}

// ---- zip：pulsewright/ 文件夹 + 一份安装说明，解压后整个拖进 plugins/ 即可 ----
const INSTALL_NOTE = [
  'Pulsewright ' + VERSION + ' 安装说明',
  '',
  '最快的方式是双击 Pulsewright-Setup-' + VERSION + '.exe，选库即装。',
  '',
  '手动装（任何系统）：',
  '1. 找到你的 Obsidian 库目录，就是放 .md 文件的那一层',
  '2. 进 .obsidian/plugins/（没有 plugins 就自己建）',
  '3. 把这一整个 pulsewright 文件夹拖进去',
  '   最后应该是 <你的库>/.obsidian/plugins/pulsewright/manifest.json',
  '4. 回 Obsidian → 设置 → 第三方插件 → 关掉「受限模式」→ 启用 Pulsewright',
  '   本来开着 Obsidian 的话按 Ctrl + R 重新加载一次',
  '',
  '.obsidian 是隐藏文件夹：Windows 在资源管理器勾「显示隐藏的项目」，',
  'macOS 在 Finder 里按 Cmd + Shift + .',
  '',
  '它不联网、不改你的笔记，只读库来算数字。',
].join('\r\n');

const zipEntries = PAYLOAD.map((name) => ({
  name: 'pulsewright/' + name,
  data: fs.readFileSync(path.join(DIST, name)),
}));
zipEntries.push({
  name: 'pulsewright/安装说明.txt',
  data: Buffer.from(INSTALL_NOTE, 'utf8'),
});
const zipPath = path.join(DIST, 'pulsewright-' + VERSION + '.zip');
fs.writeFileSync(zipPath, makeZip(zipEntries));
console.log('  ' + path.basename(zipPath) + '  ' + fs.statSync(zipPath).size + ' B');

if (ZIP_ONLY) {
  process.exit(0);
}

// ---- exe：csc 编译 WinForms，三个文件作为嵌入资源 ----
const CSC = [
  'C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe',
  'C:/Windows/Microsoft.NET/Framework/v4.0.30319/csc.exe',
].find((p) => fs.existsSync(p));
if (!CSC) {
  console.error('找不到 csc.exe，跳过 exe');
  process.exit(0);
}

const ICON = path.join(ROOT, 'scripts', 'setup', 'setup.ico');
const exePath = path.join(DIST, 'Pulsewright-Setup-' + VERSION + '.exe');

// csc 同时接受 - 与 / 两种前缀；用 - 可避开 git-bash 的 MSYS 路径改写。
const win = (p) => p.replace(/\//g, '\\');
const args = [
  '-nologo',
  '-target:winexe',
  '-platform:anycpu',
  '-optimize+',
  '-codepage:65001',
  '-out:' + win(exePath),
  ...(fs.existsSync(ICON) ? ['-win32icon:' + win(ICON)] : []),
  '-r:System.Windows.Forms.dll',
  '-r:System.Drawing.dll',
  ...PAYLOAD.map((n) => '-resource:' + win(path.join(DIST, n)) + ',payload/' + n),
  win(path.join(__dirname, 'setup', 'Installer.cs')),
];

try {
  execFileSync(CSC, args, { stdio: 'pipe' });
} catch (e) {
  const msg = (e.stderr ? e.stderr.toString() : '') + (e.stdout ? e.stdout.toString() : '');
  console.error('csc 编译失败：\n' + msg);
  process.exit(1);
}

console.log('  ' + path.basename(exePath) + '  ' + fs.statSync(exePath).size + ' B');
console.log('');
console.log('打包完成  ' + VERSION);

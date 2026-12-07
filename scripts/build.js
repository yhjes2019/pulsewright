'use strict';

// 构建：从 src/ 生成 Obsidian 运行所需的产物，再复制到 dist/。
//
// 为什么不是直接复制根目录的 main.js：Obsidian 的构建验证会先移除发布产物
// （main.js / styles.css）再跑 `npm run build`，只为确认这些文件能被重建。
// 若构建只是「把根目录的 main.js 复制到 dist/」，验证环境里根目录已被清空，
// 就会报「缺少文件：main.js」。所以源码放 src/，构建从 src/ 出发。
//
// 这个插件零依赖、不用打包器：src/main.js 就是最终产物，构建=复制 + 校验。

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ROOT = path.join(__dirname, '..');
const SRC = path.join(ROOT, 'src');
const OUT = path.join(ROOT, 'dist');

// 由 src/ 生成到仓库根；manifest.json 是手写元数据，不参与生成。
const GENERATED = [
  { from: 'main.js', to: 'main.js' },
  { from: 'styles.css', to: 'styles.css' },
];
const PUBLISH = ['main.js', 'manifest.json', 'styles.css'];

function fail(msg) {
  console.error(msg);
  process.exit(1);
}

// 1) src/ -> 根目录
for (const item of GENERATED) {
  const srcPath = path.join(SRC, item.from);
  if (!fs.existsSync(srcPath)) fail('缺少源码：src/' + item.from);
  const dstPath = path.join(ROOT, item.to);
  fs.copyFileSync(srcPath, dstPath);
}

// 2) 版本一致性：manifest.json 与 package.json 必须同版本，否则 Release tag 对不上
const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'manifest.json'), 'utf8'));
const pkg = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf8'));
if (manifest.version !== pkg.version) {
  fail('版本不一致：manifest.json ' + manifest.version + ' ≠ package.json ' + pkg.version);
}
if (manifest.minAppVersion && !/^\d+\.\d+\.\d+$/.test(manifest.minAppVersion)) {
  fail('minAppVersion 格式不对：' + manifest.minAppVersion);
}

// 3) 根目录 -> dist/
fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });
for (const name of PUBLISH) {
  const srcPath = path.join(ROOT, name);
  if (!fs.existsSync(srcPath)) fail('缺少文件：' + name);
  fs.copyFileSync(srcPath, path.join(OUT, name));
}

// 4) 报告字节与摘要，方便和 Release 资产比对
for (const name of PUBLISH) {
  const buf = fs.readFileSync(path.join(OUT, name));
  const sha = crypto.createHash('sha256').update(buf).digest('hex').slice(0, 16);
  console.log(name.padEnd(14) + String(buf.length).padStart(8) + ' B  sha256:' + sha);
}
console.log('构建完成：dist/  ' + manifest.version);

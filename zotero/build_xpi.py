#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 pulsewright-zotero 打成 Zotero 可安装的 .xpi（本质是 zip，manifest.json 在根）。

用法：
    python build_xpi.py            # 产物写到 dist/
    python build_xpi.py --out D:/Temp

只打运行必需文件，不带 tests / README / updates.json / _patch*.py。
"""
import argparse
import json
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))

# Zotero 7 加载的路径：manifest.json、bootstrap.js、content/、locale/、prefs.js(可选)
INCLUDE_DIRS = ["content", "locale"]
INCLUDE_FILES = ["manifest.json", "bootstrap.js", "prefs.js"]
# zip 里统一用正斜杠，且不带顶层目录
SKIP_NAMES = {"Thumbs.db", ".DS_Store"}


def collect():
    items = []
    for name in INCLUDE_FILES:
        full = os.path.join(ROOT, name)
        if os.path.isfile(full):
            items.append((name, full))
    for d in INCLUDE_DIRS:
        base = os.path.join(ROOT, d)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(x for x in dirnames if not x.startswith("."))
            for fn in sorted(filenames):
                if fn in SKIP_NAMES or fn.startswith("."):
                    continue
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
                items.append((rel, full))
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "dist"))
    args = ap.parse_args()

    manifest_path = os.path.join(ROOT, "manifest.json")
    with open(manifest_path, encoding="utf-8") as fh:
        manifest = json.load(fh)
    version = manifest.get("version")
    if not version:
        print("manifest.json 里没有 version", file=sys.stderr)
        return 1

    items = collect()
    missing = [n for n in ("manifest.json", "bootstrap.js") if n not in [i[0] for i in items]]
    if missing:
        print("缺少必需文件：" + ", ".join(missing), file=sys.stderr)
        return 1

    os.makedirs(args.out, exist_ok=True)
    target = os.path.join(args.out, "pulsewright-%s.xpi" % version)
    if os.path.exists(target):
        os.remove(target)

    total = 0
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel, full in items:
            with open(full, "rb") as fh:
                data = fh.read()
            # 固定时间戳，同一份源码打两次字节一致
            info = zipfile.ZipInfo(rel, date_time=(2026, 12, 6, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, data)
            total += len(data)

    size = os.path.getsize(target)
    print("pulsewright-%s.xpi  %d 个文件  %d B → %d B" % (version, len(items), total, size))
    for rel, _ in items:
        print("  " + rel)
    return 0


if __name__ == "__main__":
    sys.exit(main())

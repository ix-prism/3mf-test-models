"""校验仓库内模型与 manifest.json 一致（sha256 + 大小），并检测未拉取的 LFS 指针文件。

用法：python tools/verify.py            # 全部通过退出 0，否则退出 1
只用标准库，执行机拉取后先跑一次再测。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    doc = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    bad = 0
    for f in doc["files"]:
        p = ROOT / f["path"]
        if not p.exists():
            print(f"MISSING  {f['path']}")
            bad += 1
            continue
        head = p.read_bytes()[:64] if p.stat().st_size < 1024 else b""
        if head.startswith(b"version https://git-lfs"):
            print(f"LFS-PTR  {f['path']}（未拉取 LFS 内容：git lfs pull）")
            bad += 1
            continue
        ok = p.stat().st_size == f["size_bytes"] and sha256(p) == f["sha256"]
        print(f"{'OK      ' if ok else 'MISMATCH'} {f['path']}")
        bad += 0 if ok else 1
    print(f"{len(doc['files']) - bad}/{len(doc['files'])} 通过")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())

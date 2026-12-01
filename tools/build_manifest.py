"""生成 manifest.json：扫描 real/ 与 generated/，计算 sha256 / 大小，合并分类与来源元数据。

用法：python tools/build_manifest.py        # 新增 / 替换模型后重跑，再提交 manifest.json
只用标准库；分类映射见 CATEGORIES，真实用例元数据取 catalog/real_cases.json。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LFS_THRESHOLD_MB = 50          # 超过此大小的文件走 Git LFS（GitHub 单文件硬上限 100MB）

# 方案 4.1 样本设计矩阵：分类 → (说明, 文件)
CATEGORIES = {
    "M1": ("小文件（<5MB，<10 万面）", "real/GC042.3mf"),
    "M2": ("中等文件（5–50MB，10–50 万面）", "real/GC078.3mf"),
    "M3": ("大文件（>100MB 或 100–300 万面）", "real/GC051.3mf"),
    "M4": ("超高面数（300 万–1000 万面）", "real/GC002.3mf"),
    "M5": ("复杂几何（薄壁 / 晶格 / 悬垂）", "generated/M5_complex.stl"),
    "M6": ("多盘工程（单个 3MF 多盘）", "real/GC071.3mf"),
    "M7": ("满盘工程（单盘 30+ 件）", "real/GC067.3mf"),
    "M8": ("STEP 源文件（B-rep 装配）", "generated/M8_assembly.step"),
    "MB": ("第三方机型工程迁移（Bambu → Snapmaker U1）", "real/GC004.3mf"),
    "M1_gen": ("程序化小文件（对照）", "generated/M1_small.stl"),
    "M2_gen": ("程序化中等文件（对照）", "generated/M2_medium.stl"),
    "M3_gen": ("程序化大文件 100 万面（对照）", "generated/M3_big.3mf"),
    "M7_gen": ("程序化满盘 49 件（对照）", "generated/M7_fullplate.3mf"),
}

GENERATED = {
    "generated/M1_small.stl": {"generator": "orca-performance-test scripts/gen_samples.py --only M1", "faces": 65536},
    "generated/M2_medium.stl": {"generator": "orca-performance-test scripts/gen_samples.py --only M2", "faces": 490000},
    "generated/M3_big.3mf": {"generator": "orca-performance-test scripts/gen_samples.py --only M3", "faces": 1000000},
    "generated/M5_complex.stl": {"generator": "orca-performance-test scripts/gen_samples.py --only M5", "faces": 648},
    "generated/M7_fullplate.3mf": {"generator": "orca-performance-test scripts/gen_samples.py --only M7", "faces": 100352},
    "generated/M8_assembly.step": {"generator": "orca-performance-test scripts/gen_step_m8.py（gmsh / OpenCASCADE）",
                                   "solids": 11,
                                   "tessellation_deviation": {"linear_mm": 0.003, "angle_rad": 0.5}},
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    catalog = {c["path"]: c for c in json.load(open(ROOT / "catalog" / "real_cases.json", encoding="utf-8"))["cases"]
               if c.get("path")}
    files = {}
    for sub in ("real", "generated"):
        for p in sorted((ROOT / sub).iterdir()):
            if not p.is_file():
                continue
            rel = f"{sub}/{p.name}"
            size = p.stat().st_size
            entry = {"path": rel, "sha256": sha256(p), "size_bytes": size, "lfs": size > LFS_THRESHOLD_MB * 1048576}
            if rel in catalog:
                c = catalog[rel]
                if c["sha256"] != entry["sha256"]:
                    raise SystemExit(f"{rel}: sha256 与 catalog 登记不一致")
                entry.update({"source": "real", "case_id": c["id"], "original_name": c["original_name"],
                              "triangles": c["triangles"], "objects": c["objects"], "plates": c["plates"],
                              "printer": c["printer"]})
            elif rel in GENERATED:
                entry.update({"source": "generated", **GENERATED[rel]})
            else:
                raise SystemExit(f"{rel}: 未登记来源（加入 catalog 或 GENERATED）")
            files[rel] = entry
    cats = {}
    for cid, (desc, rel) in CATEGORIES.items():
        if rel not in files:
            raise SystemExit(f"分类 {cid} 指向的 {rel} 不存在")
        cats[cid] = {"description": desc, "path": rel, "sha256": files[rel]["sha256"]}
    doc = {"schema": 1, "categories": cats, "files": list(files.values())}
    (ROOT / "manifest.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    big = [f["path"] for f in files.values() if f["lfs"]]
    print(f"manifest.json：{len(files)} 个文件，{len(cats)} 个分类；需 LFS：{big}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

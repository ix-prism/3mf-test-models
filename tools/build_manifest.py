"""生成 manifest.json：扫描 real/、extended/、generated/、presets/ 与 derived/，计算 sha256 / 大小，合并分类与来源元数据。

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
    "M4": ("超高面数（300 万–1000 万面）", "large/LM001_GC002.3mf"),
    "M5": ("复杂几何（薄壁 / 大量悬垂 / 细小孤岛）", "real/GC072.3mf"),
    "M6": ("多盘工程（单个 3MF 多盘；主测第 1 盘，最重第 18 盘）", "real/GC071.3mf"),
    "M7": ("满盘工程（单盘 30+ 件）", "real/GC067.3mf"),
    "M8": ("STEP 源文件（B-rep 装配）", "generated/M8_assembly.step"),
    "M9": ("大 G-code（>100MB；xz 压缩入库，使用时解压）", "derived/M9_GC002_plate1.gcode.xz"),
    "MB": ("第三方机型工程迁移（Bambu P3C → Snapmaker U1；26 盘 / 15 耗材 / 1011 万面）", "extended/GC119.3mf"),
    "MB_P1S": ("旧 MB：Bambu P1S 工程迁移（对照）", "real/GC004.3mf"),
    "CM001": ("混色专项基准：混色鸡腿（Snapmaker U1 · 0.10mm Color Mixing · 70 万面）", "real/CM001.3mf"),
    "CM002": ("混色专项基准：CMYK 透光浮雕（Snapmaker U1 · 0.10mm Color Mixing · 167 万面 · 2 盘 / 5 槽）", "real/CM002.3mf"),
    "CM003": ("混色专项基准：混色时钟（Snapmaker U1 · 0.10mm Color Mixing · 57 万面 · 10 槽）", "real/CM003.3mf"),
    "CM004": ("混色专项基准：混色调色盘（Snapmaker U1 · 0.10mm Color Mixing · 2.8 万面 · 4 槽）", "real/CM004.3mf"),
    "M1_gen": ("程序化小文件（对照）", "generated/M1_small.stl"),
    "M2_gen": ("程序化中等文件（对照）", "generated/M2_medium.stl"),
    "M3_gen": ("程序化大文件 100 万面（对照）", "generated/M3_big.3mf"),
    "M5_gen": ("程序化复杂几何 648 面（对照）", "generated/M5_complex.stl"),
    "M7_gen": ("程序化满盘 49 件（对照）", "generated/M7_fullplate.3mf"),
    # Orca「添加基本体」同款几何（U1：side = 0.1 × 270 = 27mm），最简单模型的加载 / 切片 / 导出基线
    "P_cube": ("Orca 基本体：方块 27mm", "generated/primitives/cube_27mm.stl"),
    "P_cylinder": ("Orca 基本体：圆柱 r13.5 h27", "generated/primitives/cylinder_27mm.stl"),
    "P_sphere": ("Orca 基本体：球体 r13.5", "generated/primitives/sphere_27mm.stl"),
    "P_torus": ("Orca 基本体：圆环 R13.5 r3.375", "generated/primitives/torus_27mm.stl"),
    # 统一工艺 preset（方案 4.2：哈希防参数漂移），不是模型；随被测版本重新冻结
    "preset": ("统一工艺 0.20mm Standard @Snapmaker U1 (0.4 nozzle)，inherits 展开", "presets/process_0_20mm_standard_atsnapmaker_u1_0_4_nozzle.json"),
}

_PRIM = "orca-performance-test scripts/gen_primitives.py（复刻 OrcaSlicer its_make_* 与 create_mesh 尺寸）"

GENERATED = {
    "generated/M1_small.stl": {"generator": "orca-performance-test scripts/gen_samples.py --only M1", "faces": 65536},
    "generated/M2_medium.stl": {"generator": "orca-performance-test scripts/gen_samples.py --only M2", "faces": 490000},
    "generated/M3_big.3mf": {"generator": "orca-performance-test scripts/gen_samples.py --only M3", "faces": 1000000},
    "generated/M5_complex.stl": {"generator": "orca-performance-test scripts/gen_samples.py --only M5", "faces": 648},
    "generated/M7_fullplate.3mf": {"generator": "orca-performance-test scripts/gen_samples.py --only M7", "faces": 100352},
    "generated/M8_assembly.step": {"generator": "orca-performance-test scripts/gen_step_m8.py（gmsh / OpenCASCADE）",
                                   "solids": 11,
                                   "tessellation_deviation": {"linear_mm": 0.003, "angle_rad": 0.5}},
    "generated/primitives/cube_27mm.stl": {"generator": _PRIM, "faces": 12, "orca_call": "its_make_cube(27, 27, 27)"},
    "generated/primitives/cylinder_27mm.stl": {"generator": _PRIM, "faces": 720,
                                               "orca_call": "its_make_cylinder(13.5, 27)  # fa=2π/180"},
    "generated/primitives/sphere_27mm.stl": {"generator": _PRIM, "faces": 32040,
                                             "orca_call": "its_make_sphere(13.5, π/90)"},
    "generated/primitives/torus_27mm.stl": {"generator": _PRIM, "faces": 28800,
                                            "orca_call": "its_make_torus(13.5, 3.375, π/60)"},
    "presets/process_0_20mm_standard_atsnapmaker_u1_0_4_nozzle.json": {
        "generator": "orca-performance-test scripts/export_preset.py（inherits 链递归展开，136 键）",
        "source_build": "Snapmaker Orca v2.4.2 release（snapmaker-orca.exe sha256 011109a220f16ba6…）",
        "profiles_version": "02.03.09.00"},
    "derived/M9_GC002_plate1.gcode.xz": {
        "generator": "orca-performance-test scripts/gen_m9_gcode.py（命令行 --slice 1，工程自带预设）",
        "source_case": "LM001_GC002（M4，原 GC002），第 1 盘",
        "source_build": "Snapmaker Orca v2.4.2 release（snapmaker-orca.exe sha256 011109a220f16ba6…）",
        "compression": "xz preset 9",
        "unpacked_sha256": "2b4e5c87378be88752af352525dd4e799341b386435e48942a6805466a4bb725",
        "unpacked_bytes": 127457487, "motion_segments": 4409273},
}


def sha256_and_size(p: Path) -> tuple[str, int]:
    """返回文件真实 (sha256, size_bytes)；若是未拉取的 Git LFS 指针文件，则直接读取指针内登记的 oid 与 size。"""
    raw_size = p.stat().st_size
    if raw_size < 1024:
        head = p.read_bytes()
        if head.startswith(b"version https://git-lfs"):
            oid = ""
            size = 0
            for line in head.decode("utf-8", errors="replace").splitlines():
                if line.startswith("oid sha256:"):
                    oid = line.split(":", 1)[1].strip()
                elif line.startswith("size "):
                    size = int(line.split(None, 1)[1].strip())
            if oid and size > 0:
                return oid, size
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest(), raw_size


def main() -> int:
    catalog = {c["path"]: c for c in json.load(open(ROOT / "catalog" / "real_cases.json", encoding="utf-8"))["cases"]
               if c.get("path")}
    files = {}
    for sub in ("real", "large", "extended", "generated", "presets", "derived"):
        sub_dir = ROOT / sub
        if not sub_dir.is_dir():
            continue
        for p in sorted(sub_dir.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(ROOT).as_posix()
            digest, size = sha256_and_size(p)
            entry = {"path": rel, "sha256": digest, "size_bytes": size, "lfs": size > LFS_THRESHOLD_MB * 1048576}
            if rel in catalog:
                c = catalog[rel]
                if c["sha256"] != entry["sha256"]:
                    raise SystemExit(f"{rel}: sha256 与 catalog 登记不一致")
                tier = "large" if sub == "large" else ("extended" if sub == "extended" else "baseline")
                entry.update({"source": "real", "tier": tier,
                              "case_id": c["id"], "original_name": c["original_name"],
                              "triangles": c["triangles"], "objects": c["objects"], "plates": c["plates"],
                              "printer": c["printer"]})
                if c.get("legacy_id"):
                    entry["legacy_id"] = c["legacy_id"]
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

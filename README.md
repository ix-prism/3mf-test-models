# 3mf-test-models

Snapmaker Orca 性能测试用模型库（私有）。被 [orca-performance-test](https://github.com/ix-prism/orca-performance-test) 引用：执行机直接 `git clone` 本仓库，不再经远程中转传模型。

## 目录

```
real/          126 个真实 3MF 工程（约 3.8GB），文件名 = 用例 ID：GC001–GC100 为 100 例基线集，GC101–GC126 为 P3C / H3C 新机型工程；样本矩阵的代表见下表
generated/     程序化生成的样本（可复现：同一生成器重跑 sha256 一致），含 M8 STEP
presets/       统一工艺 preset（inherits 展开后的完整配置，方案 4.2 防参数漂移；随被测版本重新冻结）
derived/       由切片产物派生、冻结后压缩入库的样本（M9 大 G-code，.gcode.xz，使用时解压）
catalog/       real_cases.json：全部真实用例的元数据（原文件名、sha256、面数、件数、盘数、来源机型、是否已入库；GC101 起另记来源、许可、保存软件版本、耗材槽数）
manifest.json  本仓库每个文件的 sha256 / 大小 / 来源 / 分类映射（由 tools/build_manifest.py 生成）
tools/         build_manifest.py（重建 manifest）· verify.py（校验）
```

## 分类（对应《Snapmaker Orca 性能测试方案（Windows 基线建设）》4.1 样本设计矩阵）

| 分类 | 文件 | 内容 |
|---|---|---|
| M1 小文件 | `real/GC042.3mf` | 1.5MB，9.6 万面，Snapmaker U1 |
| M2 中等 | `real/GC078.3mf` | 5.3MB，31.5 万面，8 件，U1 |
| M3 大文件 | `real/GC051.3mf` | 35.5MB，244 万面，U1 |
| M4 超高面数 | `real/GC002.3mf` | 119MB，807 万面，单盘 70 件，U1（**Git LFS**；全集中另有 GC007 / GC009 / GC012 / GC024 也走 LFS） |
| M5 复杂几何 | `real/GC072.3mf` | 新天鹅堡：薄壁尖塔、大量悬垂与拱桥、细小孤岛，7.4MB，60.7 万面，单盘多色，U1（按「每面刀路段数」从 100 例中筛出） |
| M6 多盘 | `real/GC071.3mf` | 14MB，19 盘 / 367 件，U1；主测第 1 盘（24 件），最重第 18 盘（28 件 / 约 65 万面） |
| M7 满盘 | `real/GC067.3mf` | 16MB，单盘 34 件，U1 |
| M8 STEP | `generated/M8_assembly.step` | 程序化 B-rep 装配（11 实体，gmsh / OpenCASCADE） |
| MB 机型迁移 | `real/GC119.3mf` | Bambu Lab P3C 工程「英招·巡天」（Bambu Studio 2.09）：176MB，26 盘 / 111 件，1011 万面，15 种耗材（P3C 为 7 头），打开时迁移到 U1；S3 切第 1 盘（**Git LFS**） |
| MB_P1S | `real/GC004.3mf` | 旧 MB：Bambu Lab P1S 工程，26MB，215 万面，保留作对照 |
| M1/M2/M3/M5/M7_gen | `generated/*` | 程序化对照样本（几何确定、无工程配置） |
| M9 大 G-code | `derived/M9_GC002_plate1.gcode.xz` | 正式版 v2.4.2 切 M4（GC002）第 1 盘：121.6MB、441 万运动段，xz 压缩后 17.1MB；使用时解压并校验解压后的 sha256 |
| preset | `presets/process_0_20mm_standard_atsnapmaker_u1_0_4_nozzle.json` | 统一工艺 0.20mm Standard @Snapmaker U1，取自正式版 v2.4.2（预设包 02.03.09.00），136 键 |
| P_cube / P_cylinder / P_sphere / P_torus | `generated/primitives/*_27mm.stl` | Orca「添加基本体」同款几何（U1 side=27mm；方块 12 面、圆柱 720 面、球 32040 面、圆环 28800 面），最简单模型的基线 |

M9（>100MB 大 G-code）由正式版切 M4 单盘得到，冻结后 xz 压缩放在 `derived/`（普通 git，不占 LFS），生成器是 orca-performance-test 的 `scripts/gen_m9_gcode.py`；性能测试用到时自动解压到本地缓存并校验解压后的 sha256。真实用例全部入库到 `real/`（文件名 = 用例 ID，元数据见 `catalog/real_cases.json`）；上表是其中按样本矩阵挑出的代表。

**GC101–GC126（P3C / H3C 新机型工程）**：2026-12-03 从 MakerWorld 中国站 P3C「山海经有形」活动下载的 26 个打印配置（10 个模型），Bambu Studio 2.09 保存；机型 P3C 21 / H3C 3 / P2S 1 / P1S 1。特点是耗材槽多（最多 45 个，远超 U1 的 4 头）、盘多（最多 26 盘）、面数高（最高 1230 万面，GC118），用于覆盖新机型工程迁移到 U1。同一模型的不同配置几何相同、耗材不同（如 GC120/GC121、GC122–GC124）。这 26 例不在 orca-performance-test 的 100 例基线集（`export_cases.yaml`）里，不影响已有基线的可比性。

## 使用

```bash
git clone git@github.com:ix-prism/3mf-test-models.git   # 需要 git-lfs（17 个 >50MB 的工程走 LFS，约 2.5GB）；全集约 3.8GB
python tools/verify.py                                  # 全部 OK 再测
```

orca-performance-test 默认在同级目录 `../3mf-test-models` 找本仓库（`config/samples.yaml` 的 `models_root`，可用环境变量 `ORCA_PERF_MODELS_ROOT` 覆盖），按 `manifest.json` 的 sha256 防漂移。

## 规则

- **只读正本**：测试从这里复制副本使用，不在仓库内打开/保存工程。
- **改动即新版本**：替换任何文件 = 样本变化，基线需重建；提交前运行 `python tools/build_manifest.py` 更新 manifest。
- **大文件**：单文件 >50MB 走 Git LFS（在 `.gitattributes` 中按路径登记）；GitHub 单文件硬上限 100MB。
- **生成样本**：生成器在 orca-performance-test 的 `scripts/gen_samples.py`、`scripts/gen_step_m8.py`；3MF 的 zip 时间戳与 STEP 头时间戳已固定，跨机器重跑 sha256 一致。
- **来源与许可**：真实用例来自内部整理的模型集与 MakerWorld 公开下载（均为第三方作者作品，许可见 catalog 的 `license` 字段，含 MakerWorld Exclusive License / Standard Digital File License），仅用于内部测试，仓库保持私有，不得公开再分发。

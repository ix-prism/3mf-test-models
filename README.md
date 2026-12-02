# 3mf-test-models

Snapmaker Orca 性能测试用模型库（私有）。被 [orca-performance-test](https://github.com/ix-prism/orca-performance-test) 引用：执行机直接 `git clone` 本仓库，不再经远程中转传模型。

## 目录

```
real/          真实 3MF 工程（来自 100 个真实用例全集，按方案样本矩阵挑选的代表），文件名 = 用例 ID
generated/     程序化生成的样本（可复现：同一生成器重跑 sha256 一致），含 M8 STEP
catalog/       real_cases.json：100 个真实用例全集的元数据（原文件名、sha256、面数、件数、盘数、来源机型、是否已入库）
manifest.json  本仓库每个文件的 sha256 / 大小 / 来源 / 分类映射（由 tools/build_manifest.py 生成）
tools/         build_manifest.py（重建 manifest）· verify.py（校验）
```

## 分类（对应《Snapmaker Orca 性能测试方案（Windows 基线建设）》4.1 样本设计矩阵）

| 分类 | 文件 | 内容 |
|---|---|---|
| M1 小文件 | `real/GC042.3mf` | 1.5MB，9.6 万面，Snapmaker U1 |
| M2 中等 | `real/GC078.3mf` | 5.3MB，31.5 万面，8 件，U1 |
| M3 大文件 | `real/GC051.3mf` | 35.5MB，244 万面，U1 |
| M4 超高面数 | `real/GC002.3mf` | 119MB，807 万面，单盘 70 件，U1（**Git LFS**） |
| M5 复杂几何 | `generated/M5_complex.stl` | 程序化（真实用例集无此类） |
| M6 多盘 | `real/GC071.3mf` | 14MB，19 盘 / 367 件，U1 |
| M7 满盘 | `real/GC067.3mf` | 16MB，单盘 34 件，U1 |
| M8 STEP | `generated/M8_assembly.step` | 程序化 B-rep 装配（11 实体，gmsh / OpenCASCADE） |
| MB 机型迁移 | `real/GC004.3mf` | Bambu Lab P1S 工程，26MB，215 万面（打开时迁移到 U1） |
| M1/M2/M3/M7_gen | `generated/*` | 程序化对照样本（几何确定、无工程配置） |
| P_cube / P_cylinder / P_sphere / P_torus | `generated/primitives/*_27mm.stl` | Orca「添加基本体」同款几何（U1 side=27mm；方块 12 面、圆柱 720 面、球 32040 面、圆环 28800 面），最简单模型的基线 |

M9（大 G-code）由切片产物派生，不入库。其余 93 个真实用例只在 `catalog/real_cases.json` 登记，需要时按同样方式补入。

## 使用

```bash
git clone git@github.com:ix-prism/3mf-test-models.git   # 需要 git-lfs（GC002 走 LFS）
python tools/verify.py                                  # 全部 OK 再测
```

orca-performance-test 默认在同级目录 `../3mf-test-models` 找本仓库（`config/samples.yaml` 的 `models_root`，可用环境变量 `ORCA_PERF_MODELS_ROOT` 覆盖），按 `manifest.json` 的 sha256 防漂移。

## 规则

- **只读正本**：测试从这里复制副本使用，不在仓库内打开/保存工程。
- **改动即新版本**：替换任何文件 = 样本变化，基线需重建；提交前运行 `python tools/build_manifest.py` 更新 manifest。
- **大文件**：单文件 >50MB 走 Git LFS（在 `.gitattributes` 中按路径登记）；GitHub 单文件硬上限 100MB。
- **生成样本**：生成器在 orca-performance-test 的 `scripts/gen_samples.py`、`scripts/gen_step_m8.py`；3MF 的 zip 时间戳与 STEP 头时间戳已固定，跨机器重跑 sha256 一致。
- **来源与许可**：真实用例来自内部整理的模型集（含第三方作者作品），仅用于内部测试，仓库保持私有，不得公开再分发。

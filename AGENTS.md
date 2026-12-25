# Agent Guidelines — `3mf-test-models`

本仓库（`ix-prism/3mf-test-models`，私有）是 Snapmaker Orca 性能测试、CLI/GUI 批量回归与机型迁移测试共享的**只读基准模型正本仓库**。

详细样本矩阵、分类表与许可说明见 [README.md](README.md)；全局多仓协作规范见 [../AGENTS.md](../AGENTS.md)。

---

## 一、目录结构与资产说明

```text
3mf-test-models/
├── AGENTS.md                   # 本文件：Agent 使用与入库红线
├── README.md                   # 完整样本矩阵（M1–M9 / MB / P_* / GC001–GC126）
├── real/                       # 99 个常规基线真实 3MF（CM001–CM004 混色专项 + 95 例 <50MB 的 GC 模型）
├── large/                      # 5 个超 50MB 大模型测试集（LM001_GC002.3mf–LM005_GC024.3mf，走 Git LFS）
├── extended/                   # 26 个扩展模型 3MF（GC101–GC126，P3C/H3C 多色迁移集，多为 6–45 槽超 U1 能力；>50MB 走 Git LFS）
├── generated/                  # 确定性程序化几何样本（含 M8_assembly.step、primitives/*_27mm.stl）
├── derived/                    # 冻结派生大产物（如 M9_GC002_plate1.gcode.xz，使用时解压至外部缓存并验 SHA-256）
├── presets/                    # 冻结的展平工艺预设（防基线参数漂移）
├── catalog/real_cases.json     # 全部真实样本元数据（原文件名、SHA-256、面数、件数、盘数、来源机型、版本、槽数、许可）
├── manifest.json               # 全仓每个文件的 SHA-256 / 大小 / 分类索引（防样本漂移）
└── tools/
    ├── build_manifest.py       # 增删改样本后重建 manifest.json
    └── verify.py               # 校验本地文件完整性与 SHA-256 是否与 manifest.json 一致
```

---

## 二、不可违背的使用规则

1. **严格只读正本（Read-Only Fixture Store）**：
   - 测试脚本（`orca-runner`、`orca-test-case`、`orca-performance-test`）**只能读取或复制到外部临时目录使用**，严禁在本仓库内直接打开并另存 `.3mf`、写入切片输出、日志或缓存文件。
2. **不破坏历史基线编号**：
   - `real/GC001–GC100` 为 100 例核心基线集，`extended/GC101–GC126` 为超 U1 多槽/新机型迁移扩展集；**不得覆盖或复用已有 `GCxxx` 编号**，新增样本必须顺延编号并在 `catalog/real_cases.json` 登记元数据与来源许可。
3. **单文件体积与 Git LFS 规则**：
   - 单文件 `> 50 MB` 必须先在 `.gitattributes` 按路径登记走 Git LFS（GitHub 硬上限 100 MB）；大体积文本 G-code 优先 `.xz` 压缩存 `derived/`。
4. **任何入库/变更前必跑两步校验**：
   ```powershell
   $py = 'C:\Users\snapmaker\AppData\Local\Python\bin\python.exe'
   & $py tools/build_manifest.py    # 仅在刻意增删改样本后重建 manifest.json
   & $py tools/verify.py            # 开测前或提交前必须全部 OK
   ```
5. **保持私有与合规**：
   - 真实样本含第三方社区模型（许可见 `catalog/real_cases.json` 的 `license` 字段），仅限内部测试，禁止公开再分发或上传至外部公开仓库。

---

## 三、下游仓库引用方式

- 通过环境变量 `ORCA_PERF_MODELS_ROOT` 或默认同级路径 `../3mf-test-models` 读取；
- 下游用例/批量脚本应优先按 `catalog/real_cases.json` 中的 `id`（如 `GC017`、`GC072`）与 `manifest.json` 的 `sha256` 绑定样本，避免因文件名含中文或特殊符号导致跨平台路径问题。

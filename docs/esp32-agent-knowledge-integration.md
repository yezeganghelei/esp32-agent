# ESP32-Agent 知识库整合记录

> 版本：v1.0  
> 日期：2026-11-21  
> 范围：把三个参考工程的知识库合并进 `esp32-agent`，并提供本地检索、RAG 检索与自动回退。  
> 维护规则：新增知识文档后，更新本文件、重新生成索引、更新能力矩阵。

---

## 一、三个工程的知识库现状

| 工程 | 知识库内容 | 形态 | 规模 |
|------|------------|------|------|
| `ESP32-AI-Agent-Skill` | `references/`：LVGL、Waveshare、芯片 specs、器件/协议/电气 | Markdown | 56 篇 |
| `esp32-agent-skills` | `skills/` 659 篇 + `docs/knowledge-base/` + `docs/research/` + `data/esp32-pins.json` | Markdown + JSON | 659 技能 + 17 篇知识库 |
| `esp32-claude-workbench` | `skills/` 11 篇 + 技能内 references + `templates/` + 9 芯片 JSON | Markdown + JSON | 11 技能 + 参考 |
| `esp-rag` | 文档 + 源码的 ChromaDB + BM25 | 向量库 | 23k 文档 chunks + 182k 代码 chunks |

> 只有 `esp-rag` 是真正的向量知识库；三个工程是静态文档语料。

---

## 二、已经合并的内容

### 2.1 技能语料（此前已完成）

`src/esp32_agent/skills/corpus/`：

- `esp32-agent-skills/`：659 个 `SKILL.md`
- `esp32-claude-workbench/`：11 个技能 + references/assets
- `esp32-ai-agent-skill/`：1 个技能 + 56 篇 references

通过 `skills/data/registry.json`（731 条）提供给：

- `esp32-agent skills list/search/show`
- `esp32-agent explain <skill-id>`
- `esp32-agent hints` / 失败自动提示

### 2.2 知识库正文（本次新增）

复制到 `src/esp32_agent/knowledge/corpus/esp32-agent-skills/`：

```
knowledge-base/                    15 篇
├── README.md
├── evidence-policy.md
├── expansion-roadmap.md
├── field-failure-casebook.md          # 23 个现场案例
├── research-execution-matrix.md
├── components/                        # 4 篇
│   ├── cc1101.md
│   ├── hx711-load-cell.md
│   ├── max31865-rtd.md
│   └── w5500.md
├── protocols/                         # 4 篇
│   ├── industrial-4-20ma.md
│   ├── lora-radio-planning.md
│   ├── modbus-tcp.md
│   └── rs485-physical-layer.md
└── templates/                         # 2 篇
    ├── field-failure.md
    └── protocol-dossier.md
research/
└── field-issue-patterns.md            # 1 篇
hardware.md                            # 1 篇（实测板记录）
```

共 **17 篇**。

### 2.3 本地知识索引

- 生成脚本：`scripts/build_knowledge_registry.py`
- 索引文件：`src/esp32_agent/knowledge/data/registry.json`
- 类型分布：casebook 1、component 4、evidence 1、knowledge 5、protocol 4、template 2
- 每条记录字段：`id`、`title`、`description`、`type`、`source`、`path`、`triggers`

### 2.4 本地检索与自动回退

- `src/esp32_agent/knowledge/local.py`
  - 搜索知识库文档 + 技能 registry
  - 返回 `kind: local|skill`
- `src/esp32_agent/knowledge/__init__.py`
  - `search_auto()`：先查 esp-rag，失败/为空则本地
  - `normalize_rag_results()`：统一 RAG/本地的输出结构
- CLI：
  ```powershell
  esp32-agent knowledge search "RS485 direction" --source local
  esp32-agent knowledge search "brownout" --source rag
  esp32-agent knowledge search "field failure" --source auto
  esp32-agent explain field-failure-casebook
  ```

### 2.5 RAG 导出脚本

- `scripts/export_to_rag.py`
- 将 `knowledge/corpus` 与 `skills/corpus` 复制到：
  `<esp-rag>/source/esp32-agent/{knowledge,skills}`
- 然后执行：
  `python -m scripts.build.run`
- 只更新文档库，不重建代码库。
- 支持 `--dry-run`、`--no-build`、`--esp-rag <path>`。

> 本次**实现但未执行**导出脚本，避免修改外部 `esp-rag` 仓库和触发长时间索引构建。

---

## 三、当前验证结果

| 项目 | 状态 | 证据 |
|------|:----:|------|
| 知识库复制 | 已完成 | 17 篇 |
| 本地索引生成 | 已完成 | `registry.json`，17 条 |
| 本地检索 | 已完成 | `knowledge search --source local` 命中 |
| 自动回退 | 已完成 | 单元测试：RAG 不可用时返回本地 |
| RAG 在线检索 | 已实测 | `--source auto` 对 `brownout` 返回 RAG 结果 |
| RAG 导出脚本 | 已实现，未执行 | 需手动运行 |
| 知识验证脚本 | 已完成 | `scripts/verify_knowledge.py`，18/18 查询通过 |
| 测试 | **120 passed** | `pytest` |

---

## 四、使用方式

### 本地检索

```powershell
esp32-agent knowledge search "field failure" --source local --top 5
esp32-agent knowledge search "RS485" --source local --json
```

### RAG 检索

```powershell
$env:ESP32_RAG_URL="http://localhost:8000"
esp32-agent knowledge search "brownout" --source rag --top 5
```

### 自动回退

```powershell
esp32-agent knowledge search "OTA rollback" --source auto
```

### 查看知识文档

```powershell
esp32-agent explain field-failure-casebook
esp32-agent explain doc:knowledge-base/field-failure-casebook --full
```

### 导入 esp-rag

```powershell
python scripts/export_to_rag.py --dry-run
python scripts/export_to_rag.py --no-build
python scripts/export_to_rag.py
```

### 验证知识库

```powershell
python scripts/verify_knowledge.py
python scripts/verify_knowledge.py --json
python scripts/verify_knowledge.py --rag
```

检查项：

- registry 数量/路径/重复 ID/空标题
- 18 条查询回归集（`tests/fixtures/knowledge_questions.json`）
- auto 回退（RAG 不可用时使用本地）
- 可选：在线 RAG 查询

---

## 五、限制

1. **本地检索是关键词打分**，不是向量语义检索。
2. **RAG 导出脚本未执行**，导致 17 篇知识库尚未进入 esp-rag 索引。
3. **技能与知识文档分开索引**：技能在 `skills/registry.json`，知识在 `knowledge/registry.json`；本地检索会合并两者。
4. **不合并其他工程的数据文件**：`data/esp32-pins.json` 已被 9 芯片 facts 覆盖。
5. **不复制 esp-rag 的模型/索引/语料**，继续作为外部服务。
6. **许可证**：知识库来自 MIT 工程，保留 `UPSTREAM.md` 出处；新增文档同样记录。

---

## 六、后续维护

新增知识文档时：

1. 放入 `src/esp32_agent/knowledge/corpus/esp32-agent-skills/` 对应目录；
2. 运行：
   ```powershell
   python scripts/build_knowledge_registry.py
   ```
3. 运行测试：
   ```powershell
   $env:PYTHONPATH="src"; python -m pytest -q
   ```
4. 更新 `docs/esp32-agent-capability-matrix.md` 与 `UPSTREAM.md`。
5. 需要进入 RAG 时，运行 `scripts/export_to_rag.py`。

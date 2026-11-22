# ADR-0003: OCR/原理图生成的板卡数据按「未验证建议」处理

- Status: Accepted
- Date: 2026-11-22
- Related: `facts/boardgen.py`, `scripts/generate_board_profile.py`, `facts/boards/*/board.json`

## Context

`board.json` 可由原理图/pinout PDF 经 OCR + 启发式生成（`generate_board_profile.py`）。
OCR 会出错：模块后缀歧义（N8R2 vs N16R8）、字符误识别（`VYSNC`、`GP1048`）、
引脚关联错位（GND pad 污染）。若把生成结果当"已验证"，会误导校验与生成。

## Decision

1. 自动生成的板卡数据一律视为 **未验证建议**，必须人工/实测核对后才能标记 `[board]`。
2. `board.json` 保留 `notes`/`sources`（PDF 文件名、生成时间、需复核项）。
3. 置信度标注：
   - `[board]`：已对照原理图/实测确认；
   - `[general]`：通用知识，未核；
   - `[verify]`：需 datasheet/万用表/示波器确认。
4. OCR 结果不覆盖明确的手工/datasheet 数据；冲突时以实测/官方文档为准。
5. 校验/生成可以先用生成数据，但**硬件验收（G3）前必须核对关键引脚/供电/方向**。

## Consequences

- `board.json` 可能需人工修订；某些字段允许为空（`NULL`/未列出）而不是猜测。
- 安全相关（供电、strapping、PWDN/RESET、Flash/PSRAM）必须实测确认。
- 便于持续更新：脚本可重跑，人工修订保留在 board.json。

## Alternatives

- 完全手工维护 board.json：准确但成本高、易漏。
- 完全信任 OCR：风险高，禁止。
- OCR + 人工核对（本决策）：平衡。

## Evidence

- `facts/boardgen.py`（OCR/解析/置信度 notes）
- `scripts/generate_board_profile.py`（PDF → board.json）
- 实际案例：camera 板模块后缀歧义、`CAM_VYSNC` 归一化、GND pad 污染修正
- `esp32-camera-sccb-probe-failure` 技能中的排查顺序（机械 → 供电 → PWDN/RESET → XCLK → pin map）

# 变更记录

遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 与 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### 计划

- 新增 `sunset-review` 技能：检测因底层模型升级而失效的旧技能
- `build.py` 增加 Responses API `tools` JSON 输出
- 技能间依赖声明

## [1.0.0] — 2026-12-14

首个公开版本。

### 新增

- `wencai-writing`：中文文风引擎，含审题 SOP、句模库、写作红线与出稿前的 AI 腔门禁。
- `aigc-humanize`：解析 AIGC 检测报告，按片段定位高危句式并分级改写。
- `hotspot-forecast`：B站 / 抖音 / YouTube 热榜抓取、爆火机制归因、潜力热点预测与量化复盘。
- `plan-generator`：目标拆解排期，产出 `plan.xlsx` 与 `plan.ics`。
- `yiru-jwang-wechat-copy`：公众号推文的标题公式、体裁模板与版式规范。
- `coa-study`：教材式问答学习，含两周计划与苏格拉底式自测循环。
- `kouzi-buddy-points`：每日签到提醒与断签保护（仅提醒，不模拟交互）。

### 工程

- `scripts/build.py`：零依赖校验与四平台构建（Claude / Codex / DeepSeek / 通用 harness）。
- CI：`--check` 校验 + 全量构建。
- 明确排除第三方版权材料的原始文本（如 OCR 全文），只保留提炼后的规范。

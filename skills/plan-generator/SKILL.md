---
name: plan-generator
display_name_zh: 计划生成器
display_name_en: Plan Generator
description: "根据用户给出的目标与计划时间段内已有的安排，把目标合理拆分到每一天的日程中，并生成全英文的 plan.xlsx（凡需检索的项目均附网址）以及可直接导入日历的 plan.ics。触发词：生成计划、做计划、排计划、plan、schedule、学习计划、复习计划、日程安排。"
version: v20261024
---

# Plan Generator 计划生成器

## 用途

用户会告诉你两件事：

1. **一个目标**（例如「两周内搞懂 Transformer」「备考雅思写作」）。
2. **计划时间段**（起止日期），以及该时间段内**已经存在的安排**（课程、会议、已有日程等）。

本技能负责：把目标拆解成可执行的子任务，结合已有的安排，合理地分配到计划时间段的**每一天**，然后产出两个文件：

- **plan.xlsx**：全英文，按日列出任务清单；凡需要去检索的项目（论文、题目、教程、文档、工具、参考书等）在 `Reference URL` 列给出**真实网址**。
- **plan.ics**：标准 iCalendar 2.0 文件，可直接导入 Google Calendar / Apple 日历 / Outlook 等。

## 工作流程

### 第 1 步：收集信息

若用户未提供以下任一项，先向用户确认，**不要臆造**：

- 目标（要达成什么）。
- 计划时间段（开始日期、结束日期；时区默认 `Asia/Shanghai`）。
- 该时间段内已有的安排（日期 + 时间 + 内容）。

### 第 2 步：拆解并排期（核心）

按以下原则把目标分布到每一天：

1. **先占位已有安排**：把用户给的已有日程原样放进对应日期，类别标为 `Fixed / Existing`，不改动其时间。
2. **目标拆解**：把大目标拆成逻辑递进的子任务（典型顺序：概念铺垫 → 阅读/学习 → 动手实践 → 复盘总结）。
3. **合理分布**：
   - 每天目标相关任务的总量要与当天已有安排的强度匹配，避免某天过载、某天空白。
   - 子任务按依赖顺序排布（先铺垫后深入）。
   - 预留休息/缓冲（如周末轻量或做周复盘）。
4. **为每个子任务分配具体时间段**（开始/结束时间，24 小时制），便于导入日历。

### 第 3 步：检索并补全网址（关键）

凡任务涉及「需要去找 / 检索」的资源——论文、题目、教程、官方文档、工具、参考书等：

- 使用 WebSearch / WebFetch **实际检索**，取得真实可用的网址；
- 把网址填入该任务行的 `Reference URL` 列；
- 纯执行类、无需检索的任务（如「写学习总结」「做习题集第 3 章」）留空 `url`，但在 `Notes` 注明资料来源（若有）。
- **不要编造 URL**；检索不到就写明 `需自行检索：<关键词>`，不留假链接。

### 第 4 步：生成文件

1. 把排好的计划写成 `plan.json`（字段见下文「数据格式」）。
2. 运行本技能附带的脚本生成文件：

   ```
   python <SKILL_ROOT>/scripts/build_plan_files.py plan.json
   ```

   - 默认输出到 `plan.json` 所在目录的 `plan.xlsx` 与 `plan.ics`。
   - 可用 `--outdir <目录>` 指定输出目录。
3. **校验**：用 openpyxl 读回 `plan.xlsx` 确认行数、列名、内容无乱码；抽查 `plan.ics` 含 `VEVENT` 且日期正确。
4. 在对话中告知用户两个文件的保存路径。

## 数据格式（plan.json）

```json
{
  "meta": {
    "goal": "Understand Transformer architecture in two weeks",
    "period_start": "2026-10-26",
    "period_end": "2026-11-08",
    "timezone": "Asia/Shanghai",
    "reminder_minutes": 0
  },
  "days": [
    {
      "date": "2026-10-26",
      "items": [
        {
          "start": "09:00",
          "end": "10:30",
          "task": "Read 'Attention Is All You Need'",
          "category": "Goal / Research",
          "url": "https://arxiv.org/abs/1706.03762",
          "notes": "Focus on self-attention math"
        },
        {
          "start": "14:00",
          "end": "15:00",
          "task": "Lab meeting (existing)",
          "category": "Fixed / Existing",
          "url": "",
          "notes": "Weekly standing meeting"
        }
      ]
    }
  ]
}
```

字段说明：

- `weekday` 由脚本按 `date` 自动计算，**无需手写**。
- 某项无具体时间时省略 `start` / `end`，脚本在 xlsx 标为 `All day`，ics 生成全天事件。
- `category` 建议取值：`Goal / Research`、`Goal / Practice`、`Goal / Review`、`Fixed / Existing`、`Rest / Buffer`。
- `url` 为空字符串 `""` 即可。
- `meta.reminder_minutes`：为定时任务添加「开始前 N 分钟」提醒（默认 `0` 不提醒）。

## 输出文件规范

### plan.xlsx（全英文）

列顺序固定为：

`Date | Weekday | Start | End | Task | Category | Reference URL | Notes`

- 表头加粗、浅色填充、冻结首行、自动列宽、正文自动换行。
- 按 `Category` 做浅色区分（目标类 / 已有类 / 休息类）。
- 全部内容为**英文**；日期格式 `YYYY-MM-DD`，时间 `HH:MM`（24 小时制）。

### plan.ics

- 标准 iCalendar 2.0，含 `VERSION:2.0`、`PRODID`，每个任务一个 `VEVENT`。
- 定时任务：`DTSTART` / `DTEND` 用本地浮动时间 `YYYYMMDDTHHMMSS`（无 `TZID`，主流日历按本地时区解析）。
- 全天任务：`DTSTART;VALUE=DATE`（含次日 `DTEND`，排他约定）。
- `SUMMARY` = Task；`DESCRIPTION` 含 Category + Notes + Reference URL（若有）。
- 若 `meta.reminder_minutes > 0`，为定时任务附加 `VALARM`（开始前 N 分钟提醒）。

## 注意

- 不臆造目标细节、已有安排或网址；检索不到就如实标注「需自行检索」。
- 用户给出的已有安排**原样保留**，不改动其时间。
- 输出文件命名固定为 `plan.xlsx` / `plan.ics`；用户另有路径要求从其指定。

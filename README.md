# agent-skills-zh

**面向中文场景的 Agent Skills 集合。** 一份 `SKILL.md`，构建出 Claude / OpenAI Codex / DeepSeek / 通用 Agent harness 四种可直接加载的产物。

[![ci](https://github.com/Skywinicoud/agent-skills-zh/actions/workflows/ci.yml/badge.svg)](https://github.com/Skywinicoud/agent-skills-zh/actions/workflows/ci.yml)
[![license](https://img.shields.io/badge/license-MIT-2f6f4e.svg)](LICENSE)
[![skills](https://img.shields.io/badge/skills-7-2f6f4e.svg)](skills)
[![format](https://img.shields.io/badge/format-SKILL.md-4a5568.svg)](docs/writing-a-skill.md)
[![python](https://img.shields.io/badge/python-3.9%2B-4a5568.svg)](scripts/build.py)
[![targets](https://img.shields.io/badge/targets-claude%20%7C%20codex%20%7C%20deepseek%20%7C%20harness-4a5568.svg)](#安装)

---

## 为什么需要这个仓库

Agent 技能生态正在快速标准化：`SKILL.md` 加 YAML frontmatter 已成为 Anthropic Claude、WorkBuddy 等运行时的通用技能描述格式，Codex 以 `AGENTS.md` 作为项目级指令入口，而 DeepSeek 及多数自建 harness 只接受一份纯文本系统提示。

结果是同一个能力要维护三四份副本，且中文场景的公开技能极少——中文写作规范、AIGC 降重、国内平台热点分析这类需求，几乎没有可复用的开源实现。

本仓库解决两件事：

1. **单一事实源。** 每个技能只维护一份 `skills/<name>/SKILL.md`，`scripts/build.py` 负责派生各平台产物，避免漂移。
2. **中文场景沉淀。** 把真正跑过、有明确质量门禁的中文工作流固化为可分发的技能，而非泛泛的英文 prompt 翻译。

## 技能清单

| 技能 | 解决什么问题 | 关键设计 |
| --- | --- | --- |
| [`wencai-writing`](skills/wencai-writing/SKILL.md) | 中文成段文字的文风控制：写作、改写、拟题、润色 | 15 步审题 SOP、105 条可迁移句模、40 条写作红线、输出前 `anti_ai_audit.py` 门禁 |
| [`aigc-humanize`](skills/aigc-humanize/SKILL.md) | 降低中文文档的 AIGC 疑似度，同时保住版式、字数与事实 | 解析标红报告 → 片段级定位高危句式 → 分级改写 → 复检 |
| [`hotspot-forecast`](skills/hotspot-forecast/SKILL.md) | 视频平台热点追踪、「为什么爆」机制归因、下一个热点预测 | 三平台抓取 + 归因模型 + 预测台账量化复盘 |
| [`plan-generator`](skills/plan-generator/SKILL.md) | 把目标拆解到每一天并落到可执行文件 | 产出 `plan.xlsx` 与可导入日历的 `plan.ics`，检索项附来源网址 |
| [`yiru-jwang-wechat-copy`](skills/yiru-jwang-wechat-copy/SKILL.md) | 公众号推文文案：标题、体裁、版式一次成型 | 标题公式、固定签尾、八类体裁模板、四字对偶句式库 |
| [`coa-study`](skills/coa-study/SKILL.md) | 教材式系统学习与自测 | 11 章两周计划、苏格拉底式追问考核、进度落盘可续 |
| [`kouzi-buddy-points`](skills/kouzi-buddy-points/SKILL.md) | 每日签到提醒与连续天数保护 | 双时段提醒、7/14/28 天里程碑、断签补登；仅提醒，不模拟点击 |

每个技能的 `description` 都是**触发条件**而非介绍性文字——运行时靠它决定是否加载。这是写好技能最容易被忽略的一点，详见 [docs/writing-a-skill.md](docs/writing-a-skill.md)。

## 安装

### 通用步骤

```bash
git clone https://github.com/<your-name>/agent-skills-zh.git
cd agent-skills-zh
python scripts/build.py      # 生成 dist/，仅需标准库
```

`python scripts/build.py --check` 只做校验，适合放进 CI。

### Claude Code / WorkBuddy

技能目录本身即产物格式，拷贝到运行时扫描路径即可：

```bash
cp -r skills/wencai-writing ~/.claude/skills/
# 或 WorkBuddy
cp -r skills/wencai-writing ~/.workbuddy/skills/
```

也可直接使用预构建目录 `dist/claude/<name>/`。

### OpenAI Codex

```bash
mkdir -p ~/.codex/skills && cp -r dist/codex/skills/* ~/.codex/skills/
cp dist/codex/AGENTS.md ./AGENTS.md        # 项目级路由表，放在仓库根目录
```

`AGENTS.md` 是一张「任务类型 → 技能入口」索引，Codex 读到后按需加载具体 `SKILL.md`，无需把所有内容塞进上下文。

### DeepSeek 及兼容 OpenAI 的对话接口

`dist/deepseek/<name>.prompt.md` 是**核心版自包含单文件**：frontmatter 已剥离，`references/` 顶层细则内联，深度语料只列清单，体积普遍在 8–96 KB。带嵌套语料的技能另有 `prompt.full.md` 全量版。两者都可直接作为 `system` 消息内容。

```python
from pathlib import Path
system = Path("dist/deepseek/wencai-writing.prompt.md").read_text(encoding="utf-8")
```

### 其他 harness / 自建 Agent

`dist/harness/<name>/` 提供 `manifest.json`（名称、版本、入口、资产声明）与 `prompt.md`，按你的编排层约定读取即可。若你的 harness 支持工具调用，`scripts/` 下的脚本可直接注册为工具。

## 仓库结构

```
agent-skills-zh/
├─ skills/<name>/SKILL.md      # 唯一事实源：frontmatter + 指令正文
│  ├─ references/              # 按需查阅的细则，不占常驻上下文
│  ├─ scripts/                 # 可执行的质量门禁 / 抓取 / 生成脚本
│  └─ assets/                  # 模板与样例
├─ scripts/build.py            # 校验 + 派生四平台产物
├─ dist/                       # 构建输出（已 gitignore）
├─ docs/                       # 安装与写作规范
└─ .github/workflows/ci.yml    # 校验 + 构建
```

## 设计约定

- **零依赖。** `build.py` 只用标准库，不引入 PyYAML；frontmatter 解析器刻意保持最小实现。
- **渐进披露。** `SKILL.md` 只放决策所需内容，细则下沉到 `references/`，由模型按需读取；深度语料不内联，改为制品清单。
- **可验证。** 涉及质量的技能都带门禁脚本（如 `anti_ai_audit.py`），输出前跑一次，不靠自我评估。
- **不夹带原始语料。** 任何第三方版权材料的原始文本（如教材 OCR 全文）都不入库，只保留提炼后的规范与索引。
- **合规边界写进技能。** 例如签到类技能明确声明「仅提醒、不模拟点击、不逆向接口、不存凭据」。

## 路线图

- [ ] 增加 `sunset-review`：定期检查技能是否因底层模型升级而失效
- [ ] `build.py` 输出 OpenAI Responses API 的 `tools` JSON 形态
- [ ] 技能间依赖声明（一个技能复用另一个的 `references/`）
- [ ] 英文技能区，形成中英双向对照

## 参与贡献

欢迎提交新技能或改进既有技能。请先读 [CONTRIBUTING.md](CONTRIBUTING.md)：新技能需通过 `python scripts/build.py --check`，并在 PR 描述里说明触发条件与质量判定标准。

安全相关问题请按 [SECURITY.md](SECURITY.md) 私下报告，不要开公开 issue。

## 许可

代码与技能文本以 [MIT](LICENSE) 发布。各技能内部若引用第三方材料，以该技能目录内的声明为准；语料来源与授权边界见 [NOTICE.md](NOTICE.md)。

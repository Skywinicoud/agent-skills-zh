# agent-skills-zh

**A collection of Agent Skills built for Chinese-language workflows.** One `SKILL.md` source compiles into four loadable targets: Claude, OpenAI Codex, DeepSeek, and any generic agent harness.

[![license](https://img.shields.io/badge/license-MIT-2f6f4e.svg)](LICENSE)
[![skills](https://img.shields.io/badge/skills-7-2f6f4e.svg)](skills)
[![format](https://img.shields.io/badge/format-SKILL.md-4a5568.svg)](docs/writing-a-skill.md)
[![python](https://img.shields.io/badge/python-3.10%2B-4a5568.svg)](scripts/build.py)

---

## Why this exists

`SKILL.md` with YAML frontmatter has become the common way to describe an agent skill across runtimes. But the runtimes disagree on packaging: Claude and WorkBuddy scan a skills directory, Codex reads a project-level `AGENTS.md`, and DeepSeek (or any Chat Completions endpoint) accepts exactly one `system` message.

The usual outcome is three or four drifting copies per capability. And skills written for Chinese-language work — style control, AIGC-detection reduction, domestic platform trend analysis — are almost absent from the public ecosystem.

This repo addresses both:

1. **Single source of truth.** Each skill lives only in `skills/<name>/SKILL.md`. `scripts/build.py` derives every platform bundle, so they cannot drift.
2. **Chinese-language depth.** The skills here encode workflows that were actually run and gated, not translated English prompts.

## Skills

| Skill | What it solves | Notable design |
| --- | --- | --- |
| [`wencai-writing`](skills/wencai-writing/SKILL.md) | Style control for Chinese prose: drafting, rewriting, titling | 15-step topic-analysis SOP, 105 reusable sentence patterns, 40 writing red lines, `anti_ai_audit.py` gate before output |
| [`aigc-humanize`](skills/aigc-humanize/SKILL.md) | Lower AIGC-detection scores while preserving layout, length, and facts | Parses flagged reports, locates high-risk passages, graded rewriting, re-check |
| [`hotspot-forecast`](skills/hotspot-forecast/SKILL.md) | Video-platform trend tracking, causal attribution, next-trend prediction | Three-platform fetch + attribution model + quantified back-test ledger |
| [`plan-generator`](skills/plan-generator/SKILL.md) | Decompose a goal into daily tasks that are actually executable | Emits `plan.xlsx` and calendar-importable `plan.ics`, with source URLs |
| [`yiru-jwang-wechat-copy`](skills/yiru-jwang-wechat-copy/SKILL.md) | WeChat official-account articles: titles, genres, layout in one pass | Title formula, fixed signature block, eight genre templates |
| [`coa-study`](skills/coa-study/SKILL.md) | Textbook-driven study with self-quizzing | 11-chapter two-week plan, Socratic mastery loop, resumable progress |
| [`kouzi-buddy-points`](skills/kouzi-buddy-points/SKILL.md) | Daily check-in reminders and streak protection | Two reminder windows, 7/14/28-day milestones; reminds only, never simulates clicks |

Each `description` is a **routing key**, not a blurb — the runtime uses it to decide whether to load the skill at all. See [docs/writing-a-skill.md](docs/writing-a-skill.md).

## Install

```bash
git clone https://github.com/<your-name>/agent-skills-zh.git
cd agent-skills-zh
python scripts/build.py       # standard library only
```

`python scripts/build.py --check` validates without writing `dist/`; use it in CI.

### Claude Code / WorkBuddy

```bash
cp -r skills/wencai-writing ~/.claude/skills/
cp -r skills/wencai-writing ~/.workbuddy/skills/
```

### OpenAI Codex

```bash
mkdir -p ~/.codex/skills && cp -r dist/codex/skills/* ~/.codex/skills/
cp dist/codex/AGENTS.md ./AGENTS.md     # project-level routing table
```

### DeepSeek and OpenAI-compatible endpoints

`dist/deepseek/<name>.prompt.md` is self-contained: frontmatter stripped, all `references/` inlined. Pass it as the `system` message.

```python
from pathlib import Path
system = Path("dist/deepseek/wencai-writing.prompt.md").read_text(encoding="utf-8")
```

### Other harnesses

`dist/harness/<name>/` ships `manifest.json` (name, version, entry, assets) plus `prompt.md`. Register the scripts under `scripts/` as tools if your harness supports tool calling.

## Layout

```
agent-skills-zh/
├─ skills/<name>/SKILL.md      # single source of truth
│  ├─ references/              # detail, loaded on demand
│  ├─ scripts/                 # quality gates and generators
│  └─ assets/                  # templates and samples
├─ scripts/build.py            # validate + derive four targets
├─ docs/                       # installation and authoring guides
└─ .github/workflows/ci.yml    # validate + build
```

## Design rules

- **No dependencies.** `build.py` uses the standard library only; the frontmatter parser is deliberately minimal.
- **Progressive disclosure.** `SKILL.md` holds only what every decision needs; detail lives in `references/`.
- **Verifiable.** Skills with quality claims ship a gate script, so correctness is measured rather than self-assessed.
- **No raw third-party corpora.** Copyrighted source text (e.g. textbook OCR) is never redistributed; only derived guidance and indexes are kept.
- **Compliance stated in the skill.** The check-in skill explicitly declares: remind only, no simulated clicks, no API reverse-engineering, no credential storage.

## Roadmap

- [ ] `sunset-review`: detect skills invalidated by model upgrades
- [ ] Emit OpenAI Responses API `tools` JSON from `build.py`
- [ ] Inter-skill dependency declarations
- [ ] English-language skill section

## Contributing

New skills and improvements are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first: a skill must pass `python scripts/build.py --check` and state its trigger conditions and quality criteria in the PR.

Security issues: report privately per [SECURITY.md](SECURITY.md), never in a public issue.

## License

Code and skill text under [MIT](LICENSE). Third-party material referenced inside a skill is governed by the notice in that skill's directory.

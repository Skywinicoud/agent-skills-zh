# 在 OpenAI Codex 中使用

## 两种接入方式

### 方式一：全局技能目录（推荐）

```bash
python scripts/build.py
mkdir -p ~/.codex/skills
cp -r dist/codex/skills/* ~/.codex/skills/
```

技能就位后，在任意项目里 Codex 都能发现它们。是否加载由 `SKILL.md` 的 `description` 决定。

### 方式二：项目级 AGENTS.md

```bash
cp dist/codex/AGENTS.md ./AGENTS.md
```

`AGENTS.md` 是 Codex 的项目级指令入口，本项目生成的内容是一张路由表：

| 技能 | 适用任务 | 入口 |
| --- | --- | --- |
| `wencai-writing` | 成段中文文字 | `skills/wencai-writing/SKILL.md` |

这样做的好处是**不占常驻上下文**——Codex 先读到索引，判断需要哪个能力，再去读具体文件。

## 为什么不用单个大提示词

把七个技能的全部内容塞进 `AGENTS.md` 会让每次请求都携带上万 token，且互相干扰：文风技能的强约束会污染代码任务。索引 + 按需读取是更省钱也更准的做法。

## 组合多个技能

`AGENTS.md` 允许叠加。例如「写文档 + 降 AIGC」：

```markdown
- 成段中文文字先按 skills/wencai-writing/SKILL.md 出稿；
- 若用户提到检测标红或 AI 味，再叠加 skills/aigc-humanize/SKILL.md 走改写流程。
```

注意不要同时加载两个都主张「全局改写输出」的技能，会互相覆盖。

## 验证是否生效

```bash
codex "帮我写一段关于开源维护者处境的短文"    # 应触发 wencai-writing
codex "这份检测报告标红太多，帮我降一下"      # 应触发 aigc-humanize
```

若未触发，检查 `~/.codex/skills/<name>/SKILL.md` 是否存在、frontmatter 是否完整、`description` 里是否包含用户实际会说的话。

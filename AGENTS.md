# AGENTS.md

本文件面向在此仓库工作的编码 Agent，说明仓库约定。**技能索引**见下方「技能路由」。

## 仓库是什么

`agent-skills-zh` 是中文 Agent 技能集。唯一事实源是 `skills/<name>/SKILL.md`；`dist/` 由 `scripts/build.py` 生成，**不要手工编辑 dist/**，它已被 gitignore。

## 硬性约定

1. **零第三方依赖。** `scripts/` 只用 Python 标准库，支持 3.10+。不要引入 PyYAML、pandas、requests。
2. **frontmatter 是接口。** `name` 必须等于目录名，小写 kebab-case；`description` 写触发条件，不写功能介绍，上限 1024 字符。
3. **渐进披露。** `SKILL.md` 只放决策所需内容；细则下沉 `references/`，可执行工具放 `scripts/`。
4. **不夹带版权原文。** 任何第三方材料的原始文本都不入库，只保留提炼后的规范与索引。
5. **改动需同步 CHANGELOG.md**，并按 `type(scope): subject` 写提交信息。

## 验证

```bash
python scripts/build.py --check      # 校验 frontmatter 与目录一致性
python scripts/build.py              # 生成 dist/ 四平台产物
```

提交前两者都应为退出码 0。

## 技能路由

| 技能 | 适用任务 | 入口 |
| --- | --- | --- |
| `wencai-writing` | 任何成段中文文字的写作、改写、拟题、润色 | `skills/wencai-writing/SKILL.md` |
| `aigc-humanize` | 降低中文文档 AIGC 疑似度 | `skills/aigc-humanize/SKILL.md` |
| `hotspot-forecast` | 视频平台热点追踪、爆火归因、热点预测 | `skills/hotspot-forecast/SKILL.md` |
| `plan-generator` | 目标拆解排期，产出 xlsx 与 ics | `skills/plan-generator/SKILL.md` |
| `yiru-jwang-wechat-copy` | 公众号推文文案 | `skills/yiru-jwang-wechat-copy/SKILL.md` |
| `coa-study` | 教材式问答学习与自测 | `skills/coa-study/SKILL.md` |
| `kouzi-buddy-points` | 每日签到提醒与断签保护 | `skills/kouzi-buddy-points/SKILL.md` |

命中技能后先完整读取其 `SKILL.md`，再按需查 `references/`。

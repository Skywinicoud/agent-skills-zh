# 参与贡献

## 提交新技能

一个技能能否合并，取决于三件事：**触发条件是否明确**、**指令是否可执行**、**效果是否可验证**。

### 1. 目录与命名

```
skills/<kebab-case-name>/
├─ SKILL.md          # 必需
├─ references/       # 可选：按需读取的细则
├─ scripts/          # 可选：质量门禁或工具
└─ assets/           # 可选：模板与样例
```

目录名必须与 frontmatter 里的 `name` 完全一致，且只使用小写字母、数字与连字符。

### 2. frontmatter

```yaml
---
name: your-skill-name
description: 一句话说明「什么时候用它」，而非「它是什么」。列出触发词。
version: 1.0.0
author: <github-handle>
license: MIT
tags: 写作, 中文, 质量门禁
---
```

`description` 是运行时的**路由依据**——模型靠它判断该不该加载这个技能。写「降 AIGC 疑似度，当用户提到 AIGC 检测、降 AI 率、检测报告标红时使用」有效；写「一个很有用的写作助手」无效。上限 1024 字符。

### 3. 正文

- 首段讲清**适用场景**与**不适用场景**，边界比能力更重要。
- 步骤用编号列表，每步是一个可执行动作，不要写「深入分析」这类无法检验的指令。
- 需要模型自查的地方，给出**可判定的标准**（阈值、清单、反例）。
- 细则超过 200 行就下沉到 `references/`。
- 涉及版权材料的原始文本一律不入库，只提交提炼后的规范。

### 4. 自查

```bash
python scripts/build.py --check
python scripts/build.py           # 确认四平台产物都能生成
```

### 5. PR 描述

请包含：

- 触发条件（什么请求应该命中这个技能）
- 质量判定方式（怎么知道输出合格）
- 一条真实使用示例（输入 → 关键输出片段）
- 已知局限

## 修改既有技能

- 行为变更请同时更新该技能 `SKILL.md` 内的 `version`，并在 [CHANGELOG.md](CHANGELOG.md) 记一行。
- 语法、错别字、失效链接可直接提 PR。
- 大幅重写请先开 issue 说明动机，避免做无用功。

## 代码风格

- `scripts/` 下只依赖 Python 标准库，目标 3.10+。
- 不使用 `pandas`、`PyYAML` 等重依赖：技能要能被 fork 后零配置运行。
- 中文注释可以，但变量名、函数名用英文。

## 提交信息

采用 `type(scope): subject` 形式，例如：

```
feat(skills): add sunset-review
fix(wencai-writing): drop stale sentence pattern #37
docs: clarify codex installation
```

## 行为准则

参与本项目即表示同意遵守 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。

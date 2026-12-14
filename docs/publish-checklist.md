# 发布清单

推送到 GitHub 后逐项完成，仓库的「完整度信号」主要来自这些细节。

## 1. 仓库基本信息

**Description**（160 字符内，会出现在搜索结果里）：

```
面向中文场景的 Agent Skills 集合：一份 SKILL.md 构建出 Claude / Codex / DeepSeek / 通用 harness 四种产物。零依赖。
```

**Website** 可留空，或指向 README 的安装段。

**Topics**（影响可发现性）：

```
agent-skills  ai-agents  llm  prompt-engineering  claude  codex  deepseek
chinese  skill-md  agents-md  openai  writing-tools  developer-tools
```

## 2. 仓库设置

- [ ] About → 勾选 **Releases / Packages / Topics** 中适用于本仓库的项
- [ ] Settings → General → Features：关闭 Wikis（用 `docs/` 替代），保留 Issues
- [ ] Settings → Security → 开启 **Private vulnerability reporting**（与 `SECURITY.md` 对应）
- [ ] Settings → Branches → 为 `main` 加保护规则：要求 CI 通过、要求 PR 评审
- [ ] Settings → Actions → General → 允许 GitHub Actions 运行

## 3. 首次发布

```bash
git remote add origin https://github.com/<owner>/agent-skills-zh.git
git push -u origin main
```

然后打第一个 tag，Releases 页面会自动出现草稿：

```bash
git tag -a v1.0.0 -m "agent-skills-zh v1.0.0"
git push origin v1.0.0
```

Release 说明直接复用 `CHANGELOG.md` 的 `[1.0.0]` 段。附件可上传 CI 产出的 `dist` artifact。

## 4. 上线后核对

- [ ] README 在 GitHub 上渲染正常（表格、相对链接、badge）
- [ ] Actions 里 `ci` 已跑通，badge 可加：`![ci](https://github.com/<owner>/agent-skills-zh/actions/workflows/ci.yml/badge.svg)`
- [ ] 从干净目录 clone 一次，确认 `python scripts/build.py` 可用
- [ ] `git ls-files | grep -i corpus` 只应出现 `references/corpus/` 下的提炼笔记，不应有 OCR 全文
- [ ] Issue 模板在选择新建 issue 时可选

## 5. 持续维护的最低动作

外部评审看的是**活跃维护证据**，不是一次性提交：

- 每周至少一次有意义的提交（修 bug、补文档、扩技能）
- 对 issue 给出分类与回应，哪怕只是「已确认，纳入 v1.1」
- 每季度发一个版本 tag，`CHANGELOG.md` 与 tag 对齐
- PR 走评审流程，即使只有你自己：开 PR、跑 CI、写评审意见、合并

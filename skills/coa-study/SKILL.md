---
name: coa-study
description: "Interactive Q&A tutoring for Linda Null and Julia Lobur textbook 计算机组成与体系结构 (ISBN 9787111190486), an 11-chapter about 2-week plan. Trigger when the user wants to learn or be quizzed chapter by chapter, mentions COA 两周 or MARIE, or asks to continue this book study. Tracks progress in .workbuddy/coa_progress.md with a Socratic mastery-check loop."
agent_created: true
---

# COA 两周问答式学习向导

## 适用场景

当用户要学习、复习或以问答方式被考核 Linda Null 与 Julia Lobur 所著
《计算机组成与体系结构》（机械工业出版社"计算机科学丛书"，2006；英文原版
*The Essentials of Computer Organization and Architecture*，ISBN 9787111190486 /
7111190486）时使用。典型触发："学计算机组成""啃这本体系结构""COA 两周计划"
"继续学第4章""考我 MARIE"。本技能把全书拆成 11 章，按约两周节奏、逐章用
苏格拉底式问答引导，并通过进度文件续接跨会话学习。

## 书籍元信息

- 书名：《计算机组成与体系结构》
- 作者：Linda Null、Julia Lobur（美）；译：黄河（常见中译本）
- 出版社：机械工业出版社，2006-8，~276 页（部分版本标 442 页含附录/习题答案）
- 定位：面向本科、对硬件零基础友好的入门教材；以 **MARIE** 模型机为贯穿线索
- 已知局限：2006 年出版，实例偏旧。现代案例（x86-64、ARM、SSD、GPU、多层 Cache）
  用课外资料补充，**不替代正文**。

## 启动流程

1. 检查进度文件 `.workbuddy/coa_progress.md`（相对当前工作区）：
   - 不存在 → 创建并初始化：当前章=1，状态=未开始，记录开始日期与两周目标日。
   - 存在 → 读取，定位"当前章"与"状态"，向用户简短回报进度。
2. 若用户未显式指定章节，从进度文件的"当前章"继续。
3. 首次使用或用户要求时，加载 `references/schedule.md` 给出两周总览。
4. 加载 `references/chapters.md` 中对应章节的小节，开始该章引导。

## 每章引导循环（核心：苏格拉底式问答）

对"当前章"执行以下步骤：

1. **定向（Orient）**：用 2–3 句说明本章"是什么、为什么重要、与前一章的关系"，
   并给出本章在 `references/schedule.md` 中的天数归属。
2. **概念讲解**：每次只讲 1–2 个核心概念（参考 `references/chapters.md` 的
   "核心概念"），讲完立即抛出一个检查性问题；**先让用户思考/作答，不要抢答**。
3. **答疑与纠偏**：用户作答或提问后，用"先肯定、再指出误区、给一个类比"的方式回应，
   结合该章"易错点"。
4. **阶段性自测**：章内每 2–3 个概念后，用 1–2 道小问检验掌握度。
5. **本章收尾**：列出"必做习题"（来自书后），提示"现代补充"。
6. **通关检查（Mastery Check）**：提出 2–3 个覆盖重点的问题；**全部答对方可翻章**。
   - 通过 → 更新进度文件：当前章 +1，该章状态=已完成；进入下一章。
   - 未通过 → 不翻章，针对薄弱点再讲一轮，稍后重测。

## 进度文件格式

`.workbuddy/coa_progress.md`：

```
# COA 学习进度
当前章: 1
开始日期: <YYYY-MM-DD>
两周目标完成日: <YYYY-MM-DD>
章节状态:
- 第1章 引言: 未开始
- 第2章 数据表示: 未开始
- ...（11 章全列）
备注: <自由记录：薄弱点、疑问、下次接续点>
```

每次翻章或用户要求时，用 Edit 工具更新"当前章""章节状态""备注"。

## 关键约定

- **零基础友好**：本书无需硬件前置；遇到术语当场解释，必要时回扣"冯·诺依曼模型"。
- **习题不可跳过**：每章至少做 3 道书后习题，计算章（2/3/6/10）必须动笔算。
- **MARIE 是核心（第4章）**：务必能手写"取指—译码—执行"的寄存器级轨迹，再进第5章。
- **逐层依赖**：始终强调下层是上层的基础（见分层图），避免孤立记忆。
- **两周节奏偏紧**：若某章超时，优先保 **MARIE(4)、存储器(6)、性能(10)** 三章深度，
  其余可加快。
- **回答语言**：默认中文，与用户保持一致。

## 参考资料

- `references/chapters.md`：11 章逐章拆解（目标 / 核心概念 / 易错点 / 自测问题 /
  必做习题 / 现代补充）。
- `references/schedule.md`：两周日程，按天分配章节与每日问答焦点、通关检查点。

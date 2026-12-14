# 在 DeepSeek 中使用

DeepSeek 及兼容 OpenAI Chat Completions 的接口没有「技能目录」这一层，只有一个 `system` 消息。因此构建产物是**自包含单文件**：

```
dist/deepseek/<name>.prompt.md        # 核心版：正文 + references 顶层细则
dist/deepseek/<name>.prompt.full.md   # 全量版：连深度语料一起内联（仅部分技能有）
```

该文件已做三件事：

1. 剥离 YAML frontmatter（对话接口不解析，留着只是噪声）；
2. 把 `references/` 顶层细则**内联**，深度语料（如 `references/corpus/`）只列清单、不内联——体积从 664 KB 降到 96 KB，落回常规上下文预算；
3. 保留 `scripts/` 的清单说明，需要时可作为工具另行注册。

需要全量语料时再显式指定 `prompt.full.md`（约 664 KB，适合大上下文窗口或本地部署）。

## 直接调用

```python
from pathlib import Path
from openai import OpenAI

system = Path("dist/deepseek/wencai-writing.prompt.md").read_text(encoding="utf-8")

client = OpenAI(api_key="...", base_url="https://api.deepseek.com")
resp = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system", "content": system},
        {"role": "user", "content": "写一段关于城市清晨的短文，200 字。"},
    ],
)
print(resp.choices[0].message.content)
```

## 注意事项

- **别把所有技能塞进一个 system。** 每个技能单独一次请求，或按任务类型选择。中文文风技能的约束极强，叠在代码任务上会明显降低代码质量。
- **上下文预算。** 加载前先看一眼体积：

  ```bash
  wc -c dist/deepseek/*.prompt.md
  ```

  核心版普遍在 8–96 KB。对上下文较小的模型，可进一步只发 `skills/<name>/SKILL.md` 正文，让模型在需要细则时主动索取。
- **质量门禁脚本要单独跑。** `wencai-writing` 的 `anti_ai_audit.py`、`aigc-humanize` 的 `apply_rewrite.py` 是本地脚本，对话接口不会自动执行。把它们接进你的后处理链路，才能形成闭环。
- **温度。** 文风类任务建议 `temperature` 偏低（0.3–0.6），改写类更低。

## 其他兼容接口

任何接受长 `system` 消息的模型都可用同一份单文件（Qwen、GLM、Kimi、本地 vLLM 部署等）。若模型上下文较小，见上一节的精简版做法。

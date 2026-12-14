# 在通用 Agent harness 中使用

`dist/harness/<name>/` 是为自建编排层准备的形态，不绑定任何特定框架。

```
dist/harness/wencai-writing/
├─ manifest.json      # 元数据：名称、版本、入口、资产声明
├─ prompt.md          # 自包含提示词正文（核心版）
└─ prompt.full.md     # 全量版，含深度语料；仅当技能带嵌套语料时存在
```

## manifest.json

```json
{
  "name": "wencai-writing",
  "version": "0.1.0",
  "description": "中文成段文字的文风引擎 …",
  "entry": "prompt.md",
  "entry_full": "prompt.full.md",
  "format": "markdown",
  "inputs": ["user-request"],
  "license": "MIT",
  "source": "skills/wencai-writing/SKILL.md",
  "assets": ["assets/ocr-page-index.md"],
  "deferred": ["references/corpus/04-model-essays.md"]
}
```

字段约定：

| 字段 | 含义 |
| --- | --- |
| `entry` | 相对路径，harness 应读取该文件作为指令正文（核心版） |
| `entry_full` | 全量版入口；为 `null` 表示该技能没有嵌套语料，与 `entry` 等价 |
| `deferred` | 未内联的深度语料，需要时按路径读取 |
| `format` | 固定 `markdown`；渲染时按纯文本处理，不必解析 |
| `inputs` | 该技能期望的输入形态，目前统一为 `user-request` |
| `assets` | 需要随技能一并投递的附加文件（相对技能目录） |
| `source` | 上游事实源路径，便于追溯版本 |

## 最小集成

```python
import json, subprocess
from pathlib import Path

def load_skill(skill_dir: Path) -> tuple[dict, str]:
    manifest = json.loads((skill_dir / "manifest.json").read_text(encoding="utf-8"))
    prompt = (skill_dir / manifest["entry"]).read_text(encoding="utf-8")
    return manifest, prompt

def invoke(skill_dir: Path, user_request: str, llm) -> str:
    _, prompt = load_skill(skill_dir)
    return llm(system=prompt, user=user_request)
```

## 把脚本注册为工具

`skills/<name>/scripts/` 下的脚本可以包装成工具交给模型调用。三个原则：

1. **白名单。** 只暴露显式声明的脚本，禁止模型传任意命令。
2. **隔离。** 在技能目录内的工作区运行，限制可写路径。
3. **无凭据。** 不向脚本注入 API key、Cookie 之类的密钥；需要联网的技能在 `SKILL.md` 中已写明目标域名。

以 `hotspot-forecast` 为例，三个抓取脚本各自对应一个平台：

```bash
python skills/hotspot-forecast/scripts/bili.py      # B站热榜
python skills/hotspot-forecast/scripts/cn_hot.py    # 中文社媒热榜
python skills/hotspot-forecast/scripts/yt.py        # YouTube trending
```

把它们分别注册为 `fetch_bili_hot` / `fetch_cn_hot` / `fetch_yt_trending`，比让模型自己拼 HTTP 请求更可控。

## 版本与升级

`manifest.json` 的 `version` 只在技能行为变化时递增。生产环境请锁定版本并按 `CHANGELOG.md` 评估影响——技能正文变更会直接改变输出分布，等同一次模型侧的行为变更。

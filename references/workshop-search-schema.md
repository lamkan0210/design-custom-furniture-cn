# 厂家搜索模块输入/输出契约 v1

## 输入 JSON

```json
{
  "requirement": {
    "city": "杭州",
    "furniture": "整面书柜",
    "techniques": ["斜屋顶书柜", "柜内收纳移动梯"],
    "delivery": "杭州复尺安装",
    "requirements": [
      {"id": "one_off", "label": "承接单件", "kind": "hard"},
      {"id": "drawings", "label": "接受客户图纸", "kind": "hard"},
      {"id": "sample", "label": "可提供木饰面样板", "kind": "preference"}
    ]
  },
  "candidates": [
    {
      "name": "工坊 A",
      "conflicts": [],
      "evidence": {
        "source_url": "https://example.invalid/case",
        "actual_fabricator": "页面说明由该工坊制作；仍待核实",
        "completed_similar_work": true,
        "accepts_one_off": true,
        "accepts_customer_drawings": true,
        "delivery_coverage": true
      },
      "requirement_evidence": {
        "one_off": {"status": "met", "evidence": [{"source_url": "https://example.invalid/terms", "source_title": "服务说明（示例）", "observed_at": "2026-12-01", "level": "self_report"}]},
        "drawings": {"status": "unknown", "evidence": []},
        "sample": {"status": "met", "evidence": [{"source_url": "https://example.invalid/materials", "source_title": "材料样板（示例）", "observed_at": "2026-12-01", "level": "self_report"}]}
      }
    }
  ]
}
```

字段约束：`requirement.city` 必填且只到城市级；`furniture` 是品类/对象；`techniques` 是工艺或难点词列表；`delivery` 为服务范围。推荐使用 `requirements` 逐条声明唯一 `id`、`label` 和 `kind`（`hard` 或 `preference`）；候选以 `requirement_evidence[id]` 标注 `met`/`conflict`/`unknown`。满足/冲突须附至少一条来源 URL 证据，否则降为未知。证据可记录 `source_title`、ISO 日期 `observed_at`、`level`（`self_report`/`cross_checked`/`directly_confirmed`/`unverified`）和备注。180 天前证据会提示复核，不自动删除或证明失效。旧 `must_have` 文本仍回显但不参与判断；旧版本基础布尔字段兼容使用并标注非逐项核验。`candidates` 可省略。

## 输出解释

- `search_queries`: 可人工复制到搜索引擎/平台的中文检索语句，带用途说明。
- `candidates[].status`: `优先核验` 表示结构化硬要求有带出处的满足证据（不代表独立核验或质量推荐）；`待补证` 表示硬要求证据缺口；`排除` 只在显式硬冲突时出现。
- `requirement_results`: 逐项回报要求类型、状态及证据卡；`preference_score` 只汇总偏好满足数，不会改变硬门槛。`missing_evidence` 列出缺项、未知及陈旧证据提示。
- `maker_contacted` 固定 false；脚本不会发消息或访问外部系统。
- `source_url` 是调用者提供的出处字符串，不代表脚本已打开或验证它。

## 搜索结果线索导入

`python3 scripts/import_search_results.py examples/shunde-search-capture.json --observed-at YYYY-MM-DD --pretty` 可将运行时 Web Search 结果转换为候选发现记录。导入器按 URL 去重，但保留每次查询的来源记录；只产生 `unverified` 线索，所有 requirement status 固定为 `unknown`，绝不从标题、摘要或人工注记推出满足/冲突。生成文件可交由 `workshop_search.py` 做待核分诊。回原页面阅读并取得可追溯证据后，才可由人逐项录入 requirement_evidence。

## 安全与边界

脚本仅使用 Python 标准库，确定性处理 JSON；不做联网搜索、身份验证、商业尽调、质量认证或法律结论。证据等级由录入者声明，并非脚本核验。源页面、主体关系、材料报告和本单报价需要人工/权威渠道复核。不要传入家庭门牌、预算上限、门禁、身份证件、私人照片或不必要联系方式。外部搜索和联系由调用者遵守平台规则并取得必要授权。

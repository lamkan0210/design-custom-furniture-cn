# 厂家搜索模块输入/输出契约 v1

## 输入 JSON

```json
{
  "requirement": {
    "city": "杭州",
    "furniture": "整面书柜",
    "techniques": ["斜屋顶书柜", "柜内收纳移动梯"],
    "delivery": "杭州复尺安装",
    "must_have": ["私人单件", "接受客户图纸", "上门复尺", "安装"]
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
      }
    }
  ]
}
```

字段约束：`requirement.city` 必填且只到城市级；`furniture` 是品类/对象；`techniques` 是工艺或难点词列表；`delivery` 为服务范围；`must_have` 是可读硬要求记录。`candidates` 可省略。候选 `evidence` 只接受调用者查得的信息，未核实的布尔项填 false 或省略；只有明确冲突才填写 `conflicts`。

## 输出解释

- `search_queries`: 可人工复制到搜索引擎/平台的中文检索语句，带用途说明。
- `candidates[].status`: `优先核验` 表示所需核心证据字段齐备；`待补证` 表示证据缺口；`排除` 只在输入显式给出硬冲突时出现。
- `missing_evidence`: 逐项列出必须补齐的证据。`must_have` 目前用于报告，不会自动映射成任何通过项，避免模糊文本被误当证据。
- `maker_contacted` 固定 false；脚本不会发消息或访问外部系统。
- `source_url` 是调用者提供的出处字符串，不代表脚本已打开或验证它。

## 安全与边界

脚本仅使用 Python 标准库，确定性处理 JSON；不做联网搜索、身份验证、商业尽调、质量认证或法律结论。源页面日期、主体关系、材料报告和本单报价需要人工/权威渠道核验。不要传入家庭门牌、预算上限、门禁、身份证件、私人照片或不必要联系方式。外部搜索和联系由调用者遵守平台规则并取得必要授权。

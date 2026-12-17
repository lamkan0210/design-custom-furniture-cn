# 中国定制家具技能包

这是项目模板中的可复用领域技能副本。核心说明见 `SKILL.md`，按需读取本目录 `references/`，计算工具位于 `scripts/`。测试与 JSON 示例仍由仓库根目录的 `tests/` 和 `examples/` 维护，避免产生多份事实源。发布前用测试验证根目录脚本与本技能副本同步。

厂家搜索模块额外读取 `references/workshop-search-schema.md`，调用 `scripts/workshop_search.py`。工具生成中文检索词并整理输入证据，不执行联网搜索或外部联系。

厂家寻源使用逐项硬要求/偏好及可追溯证据卡，参阅 `references/workshop-search-schema.md`；询价与报价字段见 `references/workshop-inquiry-template.md`；项目总图及阶段计划见 `docs/maker-search-roadmap.md`。

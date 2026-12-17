# 中国定制家具设计工作流

基于 [Ryan Sarver 的 Custom Furniture Studio](https://github.com/rsarver/design-custom-furniture) 改编，面向中国大陆定制家具设计、复核、工坊寻源和中文询价协作。

> 想给这个飘窗旁做一张书桌。我量了墙到墙尺寸，拍了插座和椅子照片。请给我两个方案，检查椅子推进后的腿部空间，并整理一份能发给本地木作工坊的询价单。

本仓库是可供 AI 编程助手读取的技能包，不是家具电商/在线报价系统。可按需要从风格、尺寸、结构、图纸、找工坊、报价或展示任一阶段开始。

## 适用场景

| 阶段 | 示例 |
| --- | --- |
| 设计 | 从房间照片提取值得呼应的细节，比较两种家具轮廓并推荐 |
| 尺寸适配 | 检查抽屉、椅子、柜门、插头和通道的运动空间，标出最小净空 |
| 结构复核 | 梳理载荷路径，初步计算跨度挠度、连接转动或倾覆力矩 |
| 技术资料 | 整理尺寸平面/立面/剖面、材料五金表和待工坊确认项 |
| 寻源 | 核查中国大陆本地工坊已完成的相似项目、单件承接和交付安装能力 |
| 询价 | 生成中文询价单，比较含税状态、计价口径、运费、上楼、安装和质保 |
| 展示 | 从获批设计另做公开展示稿，移除隐私和未确认的制作宣称 |

## 安装

将本仓库放入 Codex 技能目录：

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/lamkan0210/design-custom-furniture-cn.git \
  "$HOME/.agents/skills/design-custom-furniture-cn"
```

单项目使用时放进项目的 `.agents/skills/`。技能名为 `$design-custom-furniture-cn`。尺寸与结构计算器只依赖 Python 3 标准库。

## 快速验证尺寸检查

```sh
python3 scripts/check_fit.py examples/desk.json
```

示例中的几个净空为 15 mm、15 mm、45 mm。退出码：0=已列检查通过，1=需要复核，2=输入无效。试着把 `examples/desk.json` 复制到项目文件后，将 pad 左边界从 505 改为 495 mm，第一项间隙会变为 5 mm，检查器应提示短缺。

## 快速验证结构计算

```sh
python3 scripts/check_structure.py examples/structure.json
```

示例分别演示：简支构件挠度、绕指定支撑边的静态力矩、给定转角对应的位移。它们只是合成算例，不代表任何家具的承重能力或安全认证。

## 测试

```sh
python3 -m unittest discover -s tests
```

## 中国大陆适配说明

- 默认技术尺寸用 mm，报价用人民币；要求报价写清计价单位/面积口径、含税状态、发票、物流送货范围、上楼安装、质保和有效期。
- 材料与五金必须尽可能落实到具体基材、厚度、饰面、型号和替代审批规则；“实木”“环保板”“高端五金”等泛称不作为可验证规格。
- 寻源优先验证实际完工案例和实际制作方，区分工坊与展厅/经销商；平台评价、宣传照和效果图只作线索。
- 本仓库不提供法律、税务、电气、结构安全或国家标准合规意见。涉及安全关键构造时由具备相应能力的专业人士依据现行资料复核。
- 不默认联系供应商、发送附件、下单或支付。预算、住址、个人照片和私密需求不进入公开资料。

## 上游与许可

核心工作流、几何检查器和结构计算器源自 Ryan Sarver 的 [design-custom-furniture](https://github.com/rsarver/design-custom-furniture)，本项目按原仓库 MIT License 许可分发并保留版权声明。中国本地化文档由本项目维护。计算器的接口与算例保持上游兼容；请参阅 `LICENSE`。

## OpenClaw Agent 开发模板

本项目同时提供一套可复制的企业级 Agent 项目骨架：

- `AGENTS.md`：项目治理、执行闭环、安全与验证约束
- `skills/`：领域技能；当前 `custom-furniture-cn/` 是完整领域示例
- `references/`：按需加载的专业规则和资料
- `scripts/`：确定性 Python 检查器
- `project-memory/`、`PHASES.md`、`deliverables/`：项目记忆、分阶段门禁和验收记录
- `templates/agent-project/`：用于新 Agent 项目的可复制模板
- `docs/agent-architecture.md`：原项目到通用架构的拆解映射

初始化一个新 Agent 项目：

```sh
python3 templates/agent-project/scripts/init_project.py /path/to/new-agent
python3 templates/agent-project/scripts/validate_project.py /path/to/new-agent
```

这套模板不授予任何外部系统操作权限。新项目需自行定义目标、授权边界、领域参考、人工门禁和验收证据。

### 厂家搜索模块试跑

```sh
python3 scripts/workshop_search.py examples/workshop-search.json --pretty
```

示例候选均为虚构，工具只整理证据并生成检索词，不联网、不核验、不联系厂家。输入契约见 `references/workshop-search-schema.md`；公开搜索结果可用 `scripts/import_search_results.py` 导入为未核实线索；顺德精准寻获规则见 `references/shunde-precision-sourcing.md`；本次假设案例及结果见 `examples/shunde-search-capture.json`、`examples/shunde-triage-report.json`；询价与报价归一化模板见 `references/workshop-inquiry-template.md`；项目全流程图及分步实施计划见 `docs/maker-search-roadmap.md`。

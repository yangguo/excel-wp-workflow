## 项目概述
- **名称**: Excel底稿智能审阅工作流
- **功能**: 自动化审计底稿审阅，使用大模型智能判断执行程序是否符合标准要求，生成包含统计、结果明细和问题明细的审阅报告Excel文件

### 节点清单
| 节点名 | 文件位置 | 类型 | 功能描述 | 分支逻辑 | 配置文件 |
|-------|---------|------|---------|---------|---------|
| read_excel | `nodes/read_excel_node.py` | task | 读取Excel文件，智能识别标准审计程序列和执行程序列 | - | - |
| audit_review | `nodes/audit_review_node.py` | agent | 使用大模型对每条审计数据进行审阅判断 | - | `config/audit_review_llm_cfg.json` |
| summarize_results | `nodes/summarize_results_node.py` | task | 汇总审阅结果，生成统计数据和明细 | - | - |
| generate_report | `nodes/generate_report_node.py` | task | 生成审阅报告Excel文件 | - | - |

**类型说明**: task(task节点) / agent(大模型) / condition(条件分支) / looparray(列表循环) / loopcond(条件循环)

## 输出说明
- **report_file**: 审阅报告Excel文件对象，包含 url（文件路径）和 file_type
- **summary**: 审阅摘要统计，包含 total、matched、failed、api_errors、pass_rate 等字段

## 技能使用
- 节点 `audit_review` 使用 LLM 技能 - 大模型审阅判断

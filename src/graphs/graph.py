# -*- coding: utf-8 -*-
"""
Excel底稿智能审阅工作流 - 主图编排
"""

from langgraph.graph import StateGraph, END
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import (
    GlobalState,
    GraphInput,
    GraphOutput
)

from graphs.nodes.read_excel_node import read_excel_node
from graphs.nodes.audit_review_node import audit_review_node
from graphs.nodes.summarize_results_node import summarize_results_node
from graphs.nodes.generate_report_node import generate_report_node

# 创建状态图，指定输入输出schema
builder = StateGraph(GlobalState, input_schema=GraphInput, output_schema=GraphOutput)

# 添加节点
builder.add_node("read_excel", read_excel_node)
builder.add_node("audit_review", audit_review_node, metadata={"type": "agent", "llm_cfg": "config/audit_review_llm_cfg.json"})
builder.add_node("summarize_results", summarize_results_node)
builder.add_node("generate_report", generate_report_node)

# 设置入口点
builder.set_entry_point("read_excel")

# 添加边（线性流程）
builder.add_edge("read_excel", "audit_review")
builder.add_edge("audit_review", "summarize_results")
builder.add_edge("summarize_results", "generate_report")
builder.add_edge("generate_report", END)

# 编译图
main_graph = builder.compile()

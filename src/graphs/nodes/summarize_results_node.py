# -*- coding: utf-8 -*-
"""
结果汇总节点 - 汇总审阅结果，生成统计数据和明细
"""

from typing import Dict, Any, List
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import SummarizeInput, SummarizeOutput


def summarize_results_node(state: SummarizeInput, config: RunnableConfig, runtime: Runtime[Context]) -> SummarizeOutput:
    """
    title: 结果汇总
    desc: 汇总审阅结果，生成统计数据、结果明细和问题明细
    """
    ctx = runtime.context
    
    review_results = state.review_results
    
    # 统计数据
    total = len(review_results)
    matched = sum(1 for r in review_results if r.get("is_match") == True and r.get("success") == True)
    failed = sum(1 for r in review_results if r.get("is_match") == False and r.get("success") == True)
    api_errors = sum(1 for r in review_results if r.get("success") == False)
    
    summary_stats = {
        "total": total,
        "matched": matched,
        "failed": failed,
        "api_errors": api_errors,
        "pass_rate": f"{(matched / total * 100):.2f}%" if total > 0 else "0%"
    }
    
    # 结果明细
    result_details = []
    for r in review_results:
        result_details.append({
            "sheet": r.get("sheet", ""),
            "row": r.get("row", 0),
            "standard_cell": r.get("standard_cell", ""),
            "execution_cell": r.get("execution_cell", ""),
            "execution_label": r.get("execution_label", ""),
            "result": r.get("result", ""),
            "reason": r.get("reason", ""),
            "standard_text": r.get("standard_text", ""),
            "execution_text": r.get("execution_text", "")
        })
    
    # 问题明细（不符合和API错误）
    issue_details = []
    for r in review_results:
        if r.get("is_match") == False or r.get("success") == False:
            issue_details.append({
                "sheet": r.get("sheet", ""),
                "row": r.get("row", 0),
                "standard_cell": r.get("standard_cell", ""),
                "execution_cell": r.get("execution_cell", ""),
                "execution_label": r.get("execution_label", ""),
                "result": r.get("result", ""),
                "reason": r.get("reason", ""),
                "standard_text": r.get("standard_text", ""),
                "execution_text": r.get("execution_text", "")
            })
    
    return SummarizeOutput(
        summary_stats=summary_stats,
        result_details=result_details,
        issue_details=issue_details
    )

# -*- coding: utf-8 -*-
"""
智能审阅节点 - 使用大模型对每条审计数据进行审阅判断
"""

import os
import json
from typing import Dict, Any, List
from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import AuditReviewInput, AuditReviewOutput


def audit_review_node(state: AuditReviewInput, config: RunnableConfig, runtime: Runtime[Context]) -> AuditReviewOutput:
    """
    title: 智能审阅
    desc: 使用大模型对每条审计数据进行审阅，判断执行程序是否符合标准要求
    integrations: 大语言模型
    """
    ctx = runtime.context
    
    audit_data_list = state.audit_data_list
    
    # 读取LLM配置
    cfg_file = os.path.join(os.getenv("COZE_WORKSPACE_PATH"), config['metadata']['llm_cfg'])
    with open(cfg_file, 'r') as fd:
        _cfg = json.load(fd)
    
    llm_config = _cfg.get("config", {})
    sp = _cfg.get("sp", "")
    up_tpl = Template(_cfg.get("up", ""))
    
    # 初始化LLM客户端
    from coze_coding_dev_sdk import LLMClient
    llm_client = LLMClient(ctx=ctx)
    
    review_results = []
    matched_count = 0
    failed_count = 0
    api_errors = 0
    
    # 循环审阅每条数据
    for idx, audit_data in enumerate(audit_data_list):
        standard_text = audit_data.get("standard_text", "")
        execution_text = audit_data.get("execution_text", "")
        
        # 渲染用户提示词
        user_prompt_content = up_tpl.render({
            "standard_text": standard_text[:900],
            "execution_text": execution_text[:900]
        })
        
        try:
            # 调用大模型
            messages = [
                SystemMessage(content=sp),
                HumanMessage(content=user_prompt_content)
            ]
            
            response = llm_client.invoke(
                messages=messages,
                model=llm_config.get("model", "doubao-seed-1-8-251228"),
                temperature=llm_config.get("temperature", 0.1),
                max_completion_tokens=llm_config.get("max_completion_tokens", 512),
                thinking=llm_config.get("thinking", "disabled")
            )
            
            # 解析响应
            answer_text = ""
            if isinstance(response.content, str):
                answer_text = response.content
            elif isinstance(response.content, list):
                if response.content and isinstance(response.content[0], str):
                    answer_text = " ".join(response.content)
                else:
                    text_parts = [item.get("text", "") for item in response.content if isinstance(item, dict) and item.get("type") == "text"]
                    answer_text = " ".join(text_parts)
            else:
                answer_text = str(response.content)
            
            # 判断是否符合
            is_match = False
            if "符合" in answer_text and "不符合" not in answer_text:
                is_match = True
            elif "不符合" in answer_text:
                is_match = False
            else:
                is_match = "符合" in answer_text
            
            # 提取理由
            reason = ""
            if "理由：" in answer_text:
                reason = answer_text.split("理由：")[1].strip()
            elif "理由:" in answer_text:
                reason = answer_text.split("理由:")[1].strip()
            else:
                reason = answer_text.strip()
            
            # 统计
            if is_match:
                matched_count += 1
                result = "✓ 符合"
            else:
                failed_count += 1
                result = "✗ 不符合"
            
            # 添加结果
            review_results.append({
                **audit_data,
                "result": result,
                "reason": reason,
                "raw_answer": answer_text,
                "is_match": is_match,
                "success": True
            })
            
        except Exception as e:
            api_errors += 1
            review_results.append({
                **audit_data,
                "result": "API错误",
                "reason": str(e),
                "raw_answer": "",
                "is_match": False,
                "success": False
            })
    
    return AuditReviewOutput(
        review_results=review_results,
        total_reviewed=len(review_results),
        matched_count=matched_count,
        failed_count=failed_count
    )

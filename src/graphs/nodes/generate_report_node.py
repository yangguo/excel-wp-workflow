# -*- coding: utf-8 -*-
"""
报告生成节点 - 生成审阅报告Excel文件
"""

import os
from typing import Dict, Any, List
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import GenerateReportInput, GenerateReportOutput


def generate_report_node(state: GenerateReportInput, config: RunnableConfig, runtime: Runtime[Context]) -> GenerateReportOutput:
    """
    title: 生成审阅报告
    desc: 生成审阅报告Excel文件，包含检查报告、结果明细和问题明细三个工作表
    integrations: Document Generation
    """
    ctx = runtime.context
    
    summary_stats = state.summary_stats
    result_details = state.result_details
    issue_details = state.issue_details
    
    # 使用Document Generation生成Excel报告
    from coze_coding_dev_sdk import DocumentGenerationClient, XLSXConfig
    
    config = XLSXConfig(header_bg_color="4472C4", auto_width=True)
    client = DocumentGenerationClient(xlsx_config=config)
    
    # 准备三个工作表的数据
    
    # 工作表1：检查报告统计
    report_data = [
        {"项目": "检查总计", "数值": summary_stats.get("total", 0)},
        {"项目": "符合数量", "数值": summary_stats.get("matched", 0)},
        {"项目": "不符合数量", "数值": summary_stats.get("failed", 0)},
        {"项目": "API错误数量", "数值": summary_stats.get("api_errors", 0)},
        {"项目": "通过率", "数值": summary_stats.get("pass_rate", "0%")}
    ]
    
    # 工作表2：检查结果明细
    results_data = [
        {
            "工作表": item.get("sheet", ""),
            "行号": item.get("row", 0),
            "标准单元格": item.get("standard_cell", ""),
            "执行单元格": item.get("execution_cell", ""),
            "执行对象": item.get("execution_label", ""),
            "判断结果": item.get("result", ""),
            "AI判断理由": item.get("reason", ""),
            "标准审计程序": item.get("standard_text", ""),
            "执行审计程序": item.get("execution_text", "")
        }
        for item in result_details
    ]
    
    # 工作表3：问题明细
    issues_data = [
        {
            "工作表": item.get("sheet", ""),
            "行号": item.get("row", 0),
            "标准单元格": item.get("standard_cell", ""),
            "执行单元格": item.get("execution_cell", ""),
            "执行对象": item.get("execution_label", ""),
            "结果": item.get("result", ""),
            "理由/说明": item.get("reason", ""),
            "标准审计程序": item.get("standard_text", ""),
            "执行审计程序": item.get("execution_text", "")
        }
        for item in issue_details
    ]
    
    # 创建Excel文件，包含多个工作表
    # 注意：create_xlsx_from_list 只能创建单个工作表，需要使用openpyxl创建多工作表文件
    
    import openpyxl
    import tempfile
    import os
    from datetime import datetime
    
    # 创建临时文件
    temp_dir = tempfile.mkdtemp()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    temp_file = os.path.join(temp_dir, f"audit_review_report_{timestamp}.xlsx")
    
    wb = openpyxl.Workbook()
    
    # 工作表1：检查报告
    ws_report = wb.active
    ws_report.title = "检查报告"
    ws_report.append(["项目", "数值"])
    for row in report_data:
        ws_report.append([row["项目"], row["数值"]])
    
    # 工作表2：结果明细
    ws_results = wb.create_sheet("结果明细")
    ws_results.append(["工作表", "行号", "标准单元格", "执行单元格", "执行对象", "判断结果", "AI判断理由", "标准审计程序", "执行审计程序"])
    for item in results_data:
        ws_results.append([
            item["工作表"], item["行号"], item["标准单元格"], item["执行单元格"],
            item["执行对象"], item["判断结果"], item["AI判断理由"],
            item["标准审计程序"], item["执行审计程序"]
        ])
    
    # 工作表3：问题明细
    ws_issues = wb.create_sheet("问题明细")
    ws_issues.append(["工作表", "行号", "标准单元格", "执行单元格", "执行对象", "结果", "理由/说明", "标准审计程序", "执行审计程序"])
    for item in issues_data:
        ws_issues.append([
            item["工作表"], item["行号"], item["标准单元格"], item["执行单元格"],
            item["执行对象"], item["结果"], item["理由/说明"],
            item["标准审计程序"], item["执行审计程序"]
        ])
    
    # 保存到临时文件
    wb.save(temp_file)
    
    # 上传到对象存储
    from coze_coding_dev_sdk.s3 import S3SyncStorage
    
    storage = S3SyncStorage(
        endpoint_url=os.getenv("COZE_BUCKET_ENDPOINT_URL"),
        access_key="",
        secret_key="",
        bucket_name=os.getenv("COZE_BUCKET_NAME"),
        region="cn-beijing",
    )
    
    with open(temp_file, 'rb') as f:
        file_key = storage.upload_file(
            file_content=f.read(),
            file_name=f"audit_review_report_{timestamp}.xlsx",
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    
    # 生成预签名URL
    upload_url = storage.generate_presigned_url(key=file_key, expire_time=86400)
    
    # 清理临时文件
    import shutil
    shutil.rmtree(temp_dir)
    
    return GenerateReportOutput(
        report_url=upload_url,
        report_filename=f"audit_review_report_{timestamp}.xlsx",
        summary=summary_stats
    )

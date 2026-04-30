# -*- coding: utf-8 -*-
"""
Excel底稿智能审阅工作流状态定义
"""

from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
from utils.file.file import File


class GlobalState(BaseModel):
    """全局状态定义"""
    excel_file: File = Field(..., description="待审阅的Excel底稿文件")
    audit_data_list: List[Dict[str, Any]] = Field(default=[], description="提取的审计数据列表")
    review_results: List[Dict[str, Any]] = Field(default=[], description="审阅结果列表")
    summary_stats: Dict[str, Any] = Field(default={}, description="统计数据")
    summary: Dict[str, Any] = Field(default={}, description="审阅摘要统计（用于GraphOutput）")
    report_file: File = Field(default=None, description="审阅报告Excel文件")


class GraphInput(BaseModel):
    """工作流的输入"""
    excel_file: File = Field(..., description="待审阅的Excel底稿文件")


class GraphOutput(BaseModel):
    """工作流的输出"""
    report_file: File = Field(..., description="审阅报告Excel文件")
    summary: Dict[str, Any] = Field(..., description="审阅摘要统计")


# ==================== Excel 读取节点 ====================
class ReadExcelInput(BaseModel):
    """Excel读取节点的输入"""
    excel_file: File = Field(..., description="待读取的Excel文件")


class ReadExcelOutput(BaseModel):
    """Excel读取节点的输出"""
    audit_data_list: List[Dict[str, Any]] = Field(..., description="提取的审计数据列表，每条记录包含标准审计程序和执行程序")
    total_rows: int = Field(..., description="总数据行数")


# ==================== 智能审阅节点 ====================
class AuditReviewInput(BaseModel):
    """智能审阅节点的输入"""
    audit_data_list: List[Dict[str, Any]] = Field(..., description="待审阅的审计数据列表")


class AuditReviewOutput(BaseModel):
    """智能审阅节点的输出"""
    review_results: List[Dict[str, Any]] = Field(..., description="审阅结果列表，每条包含判断结果和理由")
    total_reviewed: int = Field(..., description="已审阅总数")
    matched_count: int = Field(..., description="符合数量")
    failed_count: int = Field(..., description="不符合数量")


# ==================== 结果汇总节点 ====================
class SummarizeInput(BaseModel):
    """结果汇总节点的输入"""
    review_results: List[Dict[str, Any]] = Field(..., description="审阅结果列表")


class SummarizeOutput(BaseModel):
    """结果汇总节点的输出"""
    summary_stats: Dict[str, Any] = Field(..., description="统计数据，包含符合、不符合、API错误等统计")
    result_details: List[Dict[str, Any]] = Field(default=[], description="所有检查结果明细")
    issue_details: List[Dict[str, Any]] = Field(default=[], description="问题明细（不符合和API错误）")


# ==================== 报告生成节点 ====================
class GenerateReportInput(BaseModel):
    """报告生成节点的输入"""
    summary_stats: Dict[str, Any] = Field(..., description="统计数据")
    result_details: List[Dict[str, Any]] = Field(default=[], description="所有检查结果明细")
    issue_details: List[Dict[str, Any]] = Field(default=[], description="问题明细")


class GenerateReportOutput(BaseModel):
    """报告生成节点的输出"""
    report_file: File = Field(..., description="审阅报告Excel文件")
    report_filename: str = Field(..., description="报告文件名")
    summary: Dict[str, Any] = Field(default={}, description="审阅摘要统计")

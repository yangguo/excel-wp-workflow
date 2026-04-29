# -*- coding: utf-8 -*-
"""
Excel读取节点 - 读取Excel底稿文件，智能识别标准审计程序列和执行程序列
"""

import os
import tempfile
import urllib.request
from typing import Dict, Any, List, Optional
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import ReadExcelInput, ReadExcelOutput


def read_excel_node(state: ReadExcelInput, config: RunnableConfig, runtime: Runtime[Context]) -> ReadExcelOutput:
    """
    title: 读取Excel底稿
    desc: 读取Excel文件，智能识别标准审计程序列和执行程序列，提取有效数据行
    """
    ctx = runtime.context
    
    excel_file = state.excel_file
    file_url = excel_file.url
    
    # 判断是本地文件还是URL
    if file_url.startswith("http://") or file_url.startswith("https://"):
        # 下载文件到本地临时目录
        temp_dir = tempfile.mkdtemp()
        local_file_path = os.path.join(temp_dir, "audit_draft.xlsx")
        
        try:
            urllib.request.urlretrieve(file_url, local_file_path)
        except Exception as e:
            raise Exception(f"下载Excel文件失败: {e}")
    else:
        # 本地文件，直接使用
        local_file_path = file_url
        temp_dir = None
    
    # 读取Excel
    import openpyxl
    from openpyxl.utils import get_column_letter
    
    wb = openpyxl.load_workbook(local_file_path, data_only=True)
    ws = wb.active
    
    # 智能识别标准列和执行列
    def _detect_layout():
        max_scan_row = min(ws.max_row, 40)
        max_scan_col = min(ws.max_column, 30)
        for r in range(1, max_scan_row + 1):
            standard_col = None
            exec_cols = []
            for c in range(1, max_scan_col + 1):
                cell_value = ws.cell(row=r, column=c).value
                if cell_value is None:
                    continue
                cell_text = str(cell_value).strip()
                if ("标准" in cell_text and "审计程序" in cell_text) or ("标准审计程序" in cell_text):
                    standard_col = c
                if "执行" in cell_text and "审计程序" in cell_text:
                    exec_cols.append(c)
            if standard_col and exec_cols:
                exec_cols = sorted({c for c in exec_cols if c != standard_col})
                if exec_cols:
                    return r, standard_col, exec_cols
        return None, 1, [3]
    
    header_row, standard_col, execution_cols = _detect_layout()
    
    # 定义跳过关键词
    skip_a_keywords = {
        "序号", "审计证据", "设计有效性测试结论", "执行有效性测试结论", "测试步骤", "抽样数量",
        "测试期间&样本总量", "样本记录（如果抽样数量>1，则在下表记录其余样本）", "缺陷评估",
        "是否发现异常", "缺陷描述", "标记注释",
    }
    skip_a_exact = {"n/a", "na", "不适用", "有效", "无"}
    skip_a_symbol = {"√", "×", "✓", "✗"}
    skip_c_exact = {"n/a", "na", "不适用"}
    
    def _get_cell_value(row, col):
        """获取单元格值"""
        cell = ws.cell(row=row, column=col)
        value = cell.value
        if value is None and ws.merged_cells.ranges:
            for merged_range in ws.merged_cells.ranges:
                if cell.coordinate in merged_range:
                    value = ws.cell(row=merged_range.min_row, column=merged_range.min_col).value
                    break
        
        if value is None:
            return None
        
        str_value = str(value).strip()
        if str_value == '':
            return None
        
        return str_value
    
    def _should_skip(row_text: Optional[str], col_text: Optional[str]) -> bool:
        """判断是否应该跳过该行"""
        if row_text is None or col_text is None:
            return True
        
        row_compact = row_text.replace(" ", "").replace("\n", "").strip()
        col_compact = col_text.replace(" ", "").replace("\n", "").strip()
        
        # 检查标准列
        if row_compact in skip_a_symbol or row_compact.lower() in skip_a_exact or row_compact in skip_a_keywords:
            return True
        
        if (row_compact.startswith("*") and row_compact[1:].isdigit()) or (row_compact.startswith("#") and row_compact[1:].isdigit()):
            return True
        
        if len(row_compact) <= 10 and all(ch.isalnum() or ch in "-_./" for ch in row_compact):
            return True
        
        keywords = ("询问", "访谈", "检查", "获取", "抽取", "观察", "复核", "比对", "重新执行", "分析", "确认", "审查")
        if not any(k in row_compact for k in keywords) and "•" not in row_compact and "。" not in row_compact:
            return True
        
        # 检查执行列
        if col_compact.lower() in skip_c_exact:
            return True
        
        if len(col_compact) <= 12 and all(ch.isalnum() or ch in "-_./" for ch in col_compact):
            return True
        
        if len(row_compact) < 20 or len(col_compact) < 20:
            return True
        
        return False
    
    # 提取数据
    audit_data_list = []
    start_row = max(header_row + 1, 5) if header_row else 5
    
    empty_streak = 0
    for row in range(start_row, ws.max_row + 1):
        row_text = _get_cell_value(row, standard_col)
        
        # 检查是否有执行内容
        has_any_exec = False
        for exec_col in execution_cols:
            if _get_cell_value(row, exec_col) is not None:
                has_any_exec = True
                break
        
        if row_text is None and not has_any_exec:
            empty_streak += 1
            if empty_streak >= 30:
                break
            continue
        
        empty_streak = 0
        
        # 遍历每个执行列
        for exec_col in execution_cols:
            exec_text = _get_cell_value(row, exec_col)
            
            if _should_skip(row_text, exec_text):
                continue
            
            # 添加到数据列表
            audit_data_list.append({
                "sheet": ws.title,
                "row": row,
                "standard_cell": f"{get_column_letter(standard_col)}{row}",
                "execution_cell": f"{get_column_letter(exec_col)}{row}",
                "standard_text": row_text.strip() if row_text else "",
                "execution_text": exec_text.strip() if exec_text else "",
                "execution_label": get_column_letter(exec_col)
            })
    
    # 清理临时文件（仅当创建了临时目录时）
    if temp_dir:
        try:
            import shutil
            shutil.rmtree(temp_dir)
        except Exception:
            pass
    
    return ReadExcelOutput(
        audit_data_list=audit_data_list,
        total_rows=len(audit_data_list)
    )

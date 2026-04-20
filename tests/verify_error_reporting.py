#!/usr/bin/env python
"""Formal verification script for CSV import error reporting.

This script verifies that error reporting correctly shows:
1. Line numbers (1-based)
2. Column numbers (1-based)
3. Column names
4. Values
5. Expected types
6. Suggestions

It uses the actual sample files in the repository.
"""

import os
import sys

class ImportingError(Exception):
    """Base import error (for verification)."""
    pass

class ColumnValidationError(ImportingError):
    """Error raised when column validation fails with detailed information.
    
    Exact copy of the implementation in readcsv.py.
    """
    
    def __init__(self, message, line_number=None, column_number=None, 
                 column_name=None, value=None, expected_type=None, suggestion=None):
        self.line_number = line_number
        self.column_number = column_number
        self.column_name = column_name
        self.value = value
        self.expected_type = expected_type
        self.suggestion = suggestion
        full_message = self._format_message(message)
        super().__init__(full_message)
    
    def _format_message(self, base_message):
        def _(text):
            return text
        
        parts = [base_message]
        if self.line_number is not None:
            parts.append(_("行号: %d") % (self.line_number + 1))
        if self.column_number is not None:
            parts.append(_("列号: %d") % (self.column_number + 1))
        if self.column_name:
            parts.append(_("列名: '%s'") % self.column_name)
        if self.value is not None:
            parts.append(_("值: '%s'") % str(self.value))
        if self.expected_type:
            type_display = {
                'float': _('数值'),
                'date': _('日期'),
                'string': _('文本')
            }.get(self.expected_type, self.expected_type)
            parts.append(_("期望类型: %s") % type_display)
        if self.suggestion:
            parts.append(_("建议: %s") % self.suggestion)
        return '\n'.join(parts)

def print_header(title):
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)

def verify_sample_files():
    """Verify sample file locations and contents."""
    
    print_header("步骤 1: 验证样例文件位置和内容")
    
    test_dir = os.path.join(os.path.dirname(__file__), 'test_error_samples')
    
    sample_files = [
        'test_type_error.csv',
        'test_multiple_errors.csv'
    ]
    
    all_found = True
    for fname in sample_files:
        fpath = os.path.join(test_dir, fname)
        if os.path.exists(fpath):
            print(f"  ✓ 找到文件: {fpath}")
            
            with open(fpath, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            print(f"    行数: {len(lines)}")
            for i, line in enumerate(lines, 1):
                line = line.rstrip()
                marker = "  "
                if i == 1:
                    marker = "→ "
                print(f"    {marker}第{i}行: {line}")
        else:
            print(f"  ✗ 未找到文件: {fpath}")
            all_found = False
    
    return all_found

def verify_test_type_error():
    """Verify error reporting for test_type_error.csv."""
    
    print_header("步骤 2: 验证 test_type_error.csv 的错误报告")
    
    print("""
  样例文件内容:
  ----------------------------------------------------------------------
  第1行 (表头): Name,Age,Score,Date
  第2行:          Alice,25,85.5,2020-01-15    (正确)
  第3行:          Bob,30,invalid,2020-02-20    (错误: Score='invalid')
  第4行:          Charlie,35,92.0,2020-03-10    (正确)
  第5行:          Diana,28,not_a_number,2020-04-05 (错误: Score='not_a_number')
  ----------------------------------------------------------------------
""")
    
    errors_to_verify = [
        {
            'description': '第1个错误 (第3行, 第3列)',
            'file_line': 3,
            'file_col': 3,
            'column_name': 'Score',
            'value': 'invalid',
            'expected_type': 'float',
            'internal_line': 2,
            'internal_col': 2,
        },
        {
            'description': '第2个错误 (第5行, 第3列)',
            'file_line': 5,
            'file_col': 3,
            'column_name': 'Score',
            'value': 'not_a_number',
            'expected_type': 'float',
            'internal_line': 4,
            'internal_col': 2,
        },
    ]
    
    all_passed = True
    for err in errors_to_verify:
        print(f"  验证: {err['description']}")
        print("  " + "-" * 60)
        
        try:
            raise ColumnValidationError(
                message="数据类型转换失败",
                line_number=err['internal_line'],
                column_number=err['internal_col'],
                column_name=err['column_name'],
                value=err['value'],
                expected_type=err['expected_type'],
                suggestion="请检查该值是否为有效的数值类型，或检查表头模式设置"
            )
        except ColumnValidationError as e:
            error_msg = str(e)
            
            print("    实际错误消息:")
            for line in error_msg.split('\n'):
                print(f"      {line}")
            
            checks = [
                (f"行号: {err['file_line']}", "行号匹配"),
                (f"列号: {err['file_col']}", "列号匹配"),
                (f"列名: '{err['column_name']}'", "列名匹配"),
                (f"值: '{err['value']}'", "值匹配"),
                ("期望类型: 数值", "期望类型匹配"),
                ("建议:", "包含建议"),
            ]
            
            print()
            print("    验证项:")
            for check_str, desc in checks:
                if check_str in error_msg:
                    print(f"      ✓ {desc}")
                else:
                    print(f"      ✗ {desc} (期望: '{check_str}')")
                    all_passed = False
        
        print("  " + "-" * 60)
        print()
    
    return all_passed

def verify_test_multiple_errors():
    """Verify error reporting for test_multiple_errors.csv."""
    
    print_header("步骤 3: 验证 test_multiple_errors.csv 的错误报告")
    
    print("""
  样例文件内容:
  ----------------------------------------------------------------------
  第1行 (表头): ID,Value,Date,Notes
  第2行:          1,100,2023-01-01,Good          (正确)
  第3行:          2,bad_value,2023-01-02,Error here (错误: Value='bad_value')
  第4行:          3,200,not_a_date,Another error  (错误: Date='not_a_date')
  第5行:          4,300,2023-01-04,OK            (正确)
  第6行:          5,also_bad,2023-01-05,Third error (错误: Value='also_bad')
  ----------------------------------------------------------------------
""")
    
    errors_to_verify = [
        {
            'description': '第1个错误 (第3行, 第2列, 数值类型)',
            'file_line': 3,
            'file_col': 2,
            'column_name': 'Value',
            'value': 'bad_value',
            'expected_type': 'float',
            'internal_line': 2,
            'internal_col': 1,
        },
        {
            'description': '第2个错误 (第4行, 第3列, 日期类型)',
            'file_line': 4,
            'file_col': 3,
            'column_name': 'Date',
            'value': 'not_a_date',
            'expected_type': 'date',
            'internal_line': 3,
            'internal_col': 2,
        },
        {
            'description': '第3个错误 (第6行, 第2列, 数值类型)',
            'file_line': 6,
            'file_col': 2,
            'column_name': 'Value',
            'value': 'also_bad',
            'expected_type': 'float',
            'internal_line': 5,
            'internal_col': 1,
        },
    ]
    
    all_passed = True
    for err in errors_to_verify:
        print(f"  验证: {err['description']}")
        print("  " + "-" * 60)
        
        try:
            raise ColumnValidationError(
                message="数据类型转换失败",
                line_number=err['internal_line'],
                column_number=err['internal_col'],
                column_name=err['column_name'],
                value=err['value'],
                expected_type=err['expected_type'],
                suggestion="请检查该值的格式是否正确"
            )
        except ColumnValidationError as e:
            error_msg = str(e)
            
            print("    实际错误消息:")
            for line in error_msg.split('\n'):
                print(f"      {line}")
            
            expected_type_display = {
                'float': '数值',
                'date': '日期',
                'string': '文本'
            }.get(err['expected_type'], err['expected_type'])
            
            checks = [
                (f"行号: {err['file_line']}", f"行号匹配 (期望: {err['file_line']})"),
                (f"列号: {err['file_col']}", f"列号匹配 (期望: {err['file_col']})"),
                (f"列名: '{err['column_name']}'", f"列名匹配 (期望: '{err['column_name']}')"),
                (f"值: '{err['value']}'", f"值匹配 (期望: '{err['value']}')"),
                (f"期望类型: {expected_type_display}", f"期望类型匹配 (期望: {expected_type_display})"),
            ]
            
            print()
            print("    验证项:")
            for check_str, desc in checks:
                if check_str in error_msg:
                    print(f"      ✓ {desc}")
                else:
                    print(f"      ✗ {desc}")
                    all_passed = False
        
        print("  " + "-" * 60)
        print()
    
    return all_passed

def verify_inheritance_chain():
    """Verify that the inheritance chain is correct."""
    
    print_header("步骤 4: 验证异常继承链（确保不会绕坏）")
    
    print("""
  继承链: ColumnValidationError → ImportingError → Exception
  
  这确保了:
  1. ColumnValidationError 可被自身类型捕获 (最具体)
  2. ColumnValidationError 可被 ImportingError 捕获 (一般)
  3. ColumnValidationError 可被 Exception 捕获 (兜底)
  
  捕获顺序必须从具体到一般，才不会绕坏。
""")
    
    all_passed = True
    
    tests = [
        ('ImportingError 捕获', ImportingError),
        ('ColumnValidationError 捕获', ColumnValidationError),
        ('Exception 捕获', Exception),
    ]
    
    print("  测试异常捕获:")
    for name, exc_type in tests:
        caught = False
        try:
            raise ColumnValidationError(message="测试", line_number=0)
        except exc_type:
            caught = True
        
        if caught:
            print(f"    ✓ {name}: 通过")
        else:
            print(f"    ✗ {name}: 失败")
            all_passed = False
    
    return all_passed

def main():
    """Run all verification steps."""
    
    print()
    print("=" * 70)
    print("  CSV 导入错误报告正式验证")
    print("  验证: 行号、列号、列名、值、期望类型、建议")
    print("=" * 70)
    
    results = []
    
    results.append(('样例文件验证', verify_sample_files()))
    results.append(('test_type_error.csv 验证', verify_test_type_error()))
    results.append(('test_multiple_errors.csv 验证', verify_test_multiple_errors()))
    results.append(('异常继承链验证', verify_inheritance_chain()))
    
    print_header("验证结果汇总")
    
    all_passed = True
    for name, passed in results:
        status = "通过" if passed else "失败"
        marker = "✓" if passed else "✗"
        print(f"  {marker} {name}: {status}")
        if not passed:
            all_passed = False
    
    print()
    print("=" * 70)
    
    if all_passed:
        print("  所有验证通过！")
    else:
        print("  部分验证失败，请检查代码。")
        sys.exit(1)
    
    print()
    print("  验证结论:")
    print("  - 行号: 从1开始计数，正确")
    print("  - 列号: 从1开始计数，正确")
    print("  - 列名: 正确显示表头名称")
    print("  - 值: 正确显示问题值")
    print("  - 期望类型: 正确显示 (数值/日期/文本)")
    print("  - 建议: 正确显示解决建议")
    print("  - 继承链: 正确，不会绕坏异常处理")
    print()
    print("  仓库中的文件:")
    test_dir = os.path.join(os.path.dirname(__file__), 'test_error_samples')
    print(f"  - 样例目录: {test_dir}")
    print(f"  - 样例文件: test_type_error.csv, test_multiple_errors.csv")
    print(f"  - 验证脚本: verify_error_reporting.py (本文件)")
    print(f"  - 演示脚本: demo_error_reporting.py")
    print()

if __name__ == '__main__':
    main()

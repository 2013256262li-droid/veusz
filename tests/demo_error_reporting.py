#!/usr/bin/env python
"""Demo script showing error reporting with line/column numbers.

This script demonstrates:
1. How errors are reported with exact line and column numbers
2. The format of error messages
3. Sample error scenarios
"""

import os
import sys

class ImportingError(Exception):
    """Base import error (for demo)."""
    pass

class ColumnValidationError(ImportingError):
    """Error raised when column validation fails with detailed information.
    
    This is an exact copy of the implementation in readcsv.py.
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
            """Mock translation function."""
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

def print_separator():
    print("=" * 70)

def print_header(title):
    print()
    print_separator()
    print(f"  {title}")
    print_separator()

def demo_single_error():
    """Demo: Single type error like test_type_error.csv"""
    
    print_header("演示 1: 单个数据类型错误")
    
    print("""
  测试样例: tests/test_error_samples/test_type_error.csv
  ----------------------------------------------------------------------
  第1行: Name,Age,Score,Date  (表头行)
  第2行: Alice,25,85.5,2020-01-15  (正确)
  第3行: Bob,30,invalid,2020-02-20  (错误: Score='invalid')
  第4行: Charlie,35,92.0,2020-03-10  (正确)
  第5行: Diana,28,not_a_number,2020-04-05  (错误: Score='not_a_number')
  """)
    
    print("  第1个错误 (第3行, 第3列):")
    print("  " + "-" * 60)
    try:
        raise ColumnValidationError(
            message="数据类型转换失败",
            line_number=2,
            column_number=2,
            column_name="Score",
            value="invalid",
            expected_type="float",
            suggestion="请检查该值是否为有效的数值类型，或检查表头模式设置"
        )
    except ColumnValidationError as e:
        for line in str(e).split('\n'):
            print(f"    {line}")
    print("  " + "-" * 60)
    
    print()
    print("  第2个错误 (第5行, 第3列):")
    print("  " + "-" * 60)
    try:
        raise ColumnValidationError(
            message="数据类型转换失败",
            line_number=4,
            column_number=2,
            column_name="Score",
            value="not_a_number",
            expected_type="float",
            suggestion="请检查该值是否为有效的数值类型"
        )
    except ColumnValidationError as e:
        for line in str(e).split('\n'):
            print(f"    {line}")
    print("  " + "-" * 60)

def demo_multiple_errors():
    """Demo: Multiple errors like test_multiple_errors.csv"""
    
    print_header("演示 2: 多个不同类型的错误")
    
    print("""
  测试样例: tests/test_error_samples/test_multiple_errors.csv
  ----------------------------------------------------------------------
  第1行: ID,Value,Date,Notes  (表头行)
  第2行: 1,100,2023-01-01,Good  (正确)
  第3行: 2,bad_value,2023-01-02,Error here  (错误1: Value='bad_value')
  第4行: 3,200,not_a_date,Another error  (错误2: Date='not_a_date')
  第5行: 4,300,2023-01-04,OK  (正确)
  第6行: 5,also_bad,2023-01-05,Third error  (错误3: Value='also_bad')
  """)
    
    print("  汇总错误报告 (当发现多个错误时):")
    print("  " + "-" * 60)
    
    errors = [
        {
            'line_number': 2,
            'column_number': 1,
            'column_name': 'Value',
            'value': 'bad_value',
            'expected_type': 'float',
            'message': '数据类型转换失败'
        },
        {
            'line_number': 3,
            'column_number': 2,
            'column_name': 'Date',
            'value': 'not_a_date',
            'expected_type': 'date',
            'message': '数据类型转换失败'
        },
        {
            'line_number': 5,
            'column_number': 1,
            'column_name': 'Value',
            'value': 'also_bad',
            'expected_type': 'float',
            'message': '数据类型转换失败'
        },
    ]
    
    print(f"    发现 {len(errors)} 个数据验证错误:")
    print()
    
    for i, err in enumerate(errors, 1):
        line_info = f"行{err['line_number'] + 1}, 列{err['column_number'] + 1}"
        print(f"    错误 {i}: [{line_info}, 列名: '{err['column_name']}']")
        print(f"        值: '{err['value']}'")
        type_display = {'float': '数值', 'date': '日期', 'string': '文本'}.get(
            err['expected_type'], err['expected_type']
        )
        print(f"        期望类型: {type_display}")
        print()
    
    print("    建议: 请检查分隔符设置、表头模式和数据格式是否正确")
    print("  " + "-" * 60)

def demo_csv_format_error():
    """Demo: CSV format error like unterminated quote"""
    
    print_header("演示 3: CSV 格式错误")
    
    print("""
  错误场景: CSV 文件中有未闭合的引号
  ----------------------------------------------------------------------
  第1行: Name,Age  (正确)
  第2行: Alice,25  (正确)
  第3行: Bob,"30  (错误: 引号未闭合)
  """)
    
    print("  错误报告:")
    print("  " + "-" * 60)
    try:
        raise ColumnValidationError(
            message='CSV格式错误: unterminated quote',
            line_number=2,
            value='Bob,"30',
            suggestion="请检查文件格式和分隔符设置，确保所有引号都正确闭合"
        )
    except ColumnValidationError as e:
        for line in str(e).split('\n'):
            print(f"    {line}")
    print("  " + "-" * 60)

def demo_inheritance():
    """Demo: Exception inheritance chain"""
    
    print_header("演示 4: 异常继承链验证")
    
    print("""
  继承链: ColumnValidationError -> ImportingError -> Exception
  这确保了异常能被正确捕获，不会绕坏异常处理链路。
  """)
    
    print("  测试 1: ColumnValidationError 可被 ImportingError 捕获...")
    caught = False
    try:
        raise ColumnValidationError(message="测试错误", line_number=0)
    except ImportingError:
        caught = True
        print("    通过: 被 ImportingError 捕获")
    
    print("  测试 2: ColumnValidationError 可被自身类型捕获...")
    caught_specific = False
    try:
        raise ColumnValidationError(message="测试错误")
    except ColumnValidationError:
        caught_specific = True
        print("    通过: 被 ColumnValidationError 捕获")
    
    print("  测试 3: ColumnValidationError 可被 Exception 捕获...")
    caught_generic = False
    try:
        raise ColumnValidationError(message="测试错误")
    except Exception:
        caught_generic = True
        print("    通过: 被 Exception 捕获")
    
    if caught and caught_specific and caught_generic:
        print()
        print("  通过: 异常继承链正确，不会绕坏异常处理链路")

def show_test_files():
    """Show test file locations"""
    
    print_header("测试样例文件位置")
    
    test_dir = os.path.join(os.path.dirname(__file__), 'test_error_samples')
    
    print(f"""
  测试文件目录: {test_dir}
  
  1. test_type_error.csv
     - 用途: 测试单个列的数据类型错误
     - 错误位置:
       * 第3行, 第3列: Score='invalid' (期望数值)
       * 第5行, 第3列: Score='not_a_number' (期望数值)
  
  2. test_multiple_errors.csv
     - 用途: 测试多个不同类型的错误
     - 错误位置:
       * 第3行, 第2列: Value='bad_value' (期望数值)
       * 第4行, 第3列: Date='not_a_date' (期望日期)
       * 第6行, 第2列: Value='also_bad' (期望数值)
  """)

def main():
    """Run all demos"""
    
    print()
    print_separator()
    print("  CSV 导入错误报告演示")
    print("  显示行列定位和提示内容")
    print_separator()
    
    demo_inheritance()
    demo_single_error()
    demo_multiple_errors()
    demo_csv_format_error()
    show_test_files()
    
    print()
    print_separator()
    print("  演示完成")
    print_separator()
    print()
    print("  错误报告包含:")
    print("    ✓ 行号 (从1开始计数)")
    print("    ✓ 列号 (从1开始计数)")
    print("    ✓ 列名 (如果已识别)")
    print("    ✓ 问题值 (具体内容)")
    print("    ✓ 期望类型 (数值/日期/文本)")
    print("    ✓ 解决建议 (针对具体问题)")
    print()
    print("  异常处理链路:")
    print("    ✓ ColumnValidationError 继承自 ImportingError")
    print("    ✓ 捕获顺序从具体到一般，不会绕坏")
    print()

if __name__ == '__main__':
    main()

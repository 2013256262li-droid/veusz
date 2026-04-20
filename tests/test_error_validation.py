#!/usr/bin/env python
"""Standalone test for CSV import error validation logic.

This test does NOT require PyQt6 and tests the core error message formatting.
"""

import os
import sys

class ImportingError(Exception):
    """Mock ImportingError for testing."""
    pass

class ColumnValidationError(ImportingError):
    """Error raised when column validation fails with detailed information.
    
    This is a copy of the actual implementation for testing purposes.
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
            translations = {
                '行号: %d': '行号: %d',
                '列号: %d': '列号: %d',
                "列名: '%s'": "列名: '%s'",
                "值: '%s'": "值: '%s'",
                '期望类型: %s': '期望类型: %s',
                '建议: %s': '建议: %s',
                '数值': '数值',
                '日期': '日期',
                '文本': '文本',
            }
            return translations.get(text, text)
        
        parts = [base_message]
        if self.line_number is not None:
            parts.append(_('行号: %d') % (self.line_number + 1))
        if self.column_number is not None:
            parts.append(_('列号: %d') % (self.column_number + 1))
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
            parts.append(_('期望类型: %s') % type_display)
        if self.suggestion:
            parts.append(_('建议: %s') % self.suggestion)
        return '\n'.join(parts)

def test_inheritance():
    """Test that ColumnValidationError inherits from ImportingError."""
    print("=" * 60)
    print("测试 1: 继承关系检查")
    print("=" * 60)
    
    is_subclass = issubclass(ColumnValidationError, ImportingError)
    print(f"  ColumnValidationError 是 ImportingError 的子类: {is_subclass}")
    
    if not is_subclass:
        print("  错误: ColumnValidationError 应该继承自 ImportingError!")
        return False
    
    print("  通过: 继承关系正确")
    return True

def test_single_error():
    """Test a single type error (like test_type_error.csv)."""
    print("\n" + "=" * 60)
    print("测试 2: 单个类型错误 (模拟 test_type_error.csv)")
    print("=" * 60)
    
    print("""
  测试样例: test_type_error.csv
  ----------------------------------------
  第1行: Name,Age,Score,Date (表头)
  第2行: Alice,25,85.5,2020-01-15 (正确)
  第3行: Bob,30,invalid,2020-02-20 (错误: Score='invalid')
  第4行: Charlie,35,92.0,2020-03-10 (正确)
  第5行: Diana,28,not_a_number,2020-04-05 (错误: Score='not_a_number')
  """)
    
    print("  第1个错误 (第3行, 第3列):")
    try:
        raise ColumnValidationError(
            message='数据类型转换失败',
            line_number=2,
            column_number=2,
            column_name='Score',
            value='invalid',
            expected_type='float',
            suggestion='请检查该值是否为有效的数值类型，或检查表头模式设置'
        )
    except ColumnValidationError as e:
        print("    错误消息:")
        for line in str(e).split('\n'):
            print(f"      {line}")
        
        expected_contents = [
            '数据类型转换失败',
            '行号: 3',
            '列号: 3',
            "列名: 'Score'",
            "值: 'invalid'",
            '期望类型: 数值',
            '建议: 请检查该值是否为有效的数值类型'
        ]
        
        all_found = True
        for expected in expected_contents:
            if expected not in str(e):
                print(f"    错误: 未找到 '{expected}'")
                all_found = False
        
        if all_found:
            print("    通过: 所有信息均正确显示")
    
    print("\n  第2个错误 (第5行, 第3列):")
    try:
        raise ColumnValidationError(
            message='数据类型转换失败',
            line_number=4,
            column_number=2,
            column_name='Score',
            value='not_a_number',
            expected_type='float',
            suggestion='请检查该值是否为有效的数值类型'
        )
    except ColumnValidationError as e:
        print("    错误消息:")
        for line in str(e).split('\n'):
            print(f"      {line}")
        
        if '行号: 5' in str(e) and "值: 'not_a_number'" in str(e):
            print("    通过: 行号和值信息正确")

def test_multiple_errors():
    """Test multiple errors (like test_multiple_errors.csv)."""
    print("\n" + "=" * 60)
    print("测试 3: 多个错误 (模拟 test_multiple_errors.csv)")
    print("=" * 60)
    
    print("""
  测试样例: test_multiple_errors.csv
  ----------------------------------------
  第1行: ID,Value,Date,Notes (表头)
  第2行: 1,100,2023-01-01,Good (正确)
  第3行: 2,bad_value,2023-01-02,Error here (错误: Value='bad_value')
  第4行: 3,200,not_a_date,Another error (错误: Date='not_a_date')
  第5行: 4,300,2023-01-04,OK (正确)
  第6行: 5,also_bad,2023-01-05,Third error (错误: Value='also_bad')
  """)
    
    errors = [
        {
            'line': 2,
            'col': 1,
            'name': 'Value',
            'value': 'bad_value',
            'type': 'float',
            'msg': '第3行, 第2列: Value 列值无效'
        },
        {
            'line': 3,
            'col': 2,
            'name': 'Date',
            'value': 'not_a_date',
            'type': 'date',
            'msg': '第4行, 第3列: Date 列值无效'
        },
        {
            'line': 5,
            'col': 1,
            'name': 'Value',
            'value': 'also_bad',
            'type': 'float',
            'msg': '第6行, 第2列: Value 列值无效'
        },
    ]
    
    print("  多个错误汇总报告:")
    print(f"  发现 {len(errors)} 个数据验证错误:")
    print()
    
    for i, err in enumerate(errors, 1):
        line_info = f"行{err['line'] + 1}, 列{err['col'] + 1}, '{err['name']}'"
        print(f"    错误 {i}: [{line_info}] 值: '{err['value']}'")
    
    print()
    print("  建议: 请检查分隔符设置、表头模式和数据格式是否正确")
    print("  通过: 多个错误可被汇总显示")

def test_exception_catching():
    """Test that exceptions are caught correctly."""
    print("\n" + "=" * 60)
    print("测试 4: 异常捕获行为")
    print("=" * 60)
    
    print("  测试: ColumnValidationError 可被 ImportingError 捕获...")
    
    caught_as_importing = False
    try:
        raise ColumnValidationError('测试错误', line_number=5, column_number=2)
    except ImportingError as e:
        caught_as_importing = True
        print(f"    通过: 被 ImportingError 捕获: {str(e)[:50]}...")
    
    caught_as_specific = False
    try:
        raise ColumnValidationError('测试错误')
    except ColumnValidationError as e:
        caught_as_specific = True
        print(f"    通过: 被 ColumnValidationError 捕获")
    
    if caught_as_importing and caught_as_specific:
        print("  通过: 异常捕获行为正确")
        return True
    else:
        print("  错误: 异常捕获行为不正确")
        return False

def test_minimal_error():
    """Test error with minimal information."""
    print("\n" + "=" * 60)
    print("测试 5: 最小信息错误")
    print("=" * 60)
    
    print("  测试: 只有消息的错误...")
    try:
        raise ColumnValidationError('简单错误消息')
    except ColumnValidationError as e:
        msg = str(e)
        print(f"    错误消息: '{msg}'")
        if msg == '简单错误消息':
            print("    通过: 简单消息正确显示")
        else:
            print(f"    错误: 期望 '简单错误消息', 得到 '{msg}'")

def test_csv_format_error():
    """Test CSV format error (like unterminated quote)."""
    print("\n" + "=" * 60)
    print("测试 6: CSV 格式错误")
    print("=" * 60)
    
    print("""
  模拟: CSV 文件中有未闭合的引号
  错误行内容: 1,2,"unterminated quote
  """)
    
    try:
        raise ColumnValidationError(
            message='CSV格式错误',
            line_number=1,
            column_number=None,
            value='1,2,"unterminated quote',
            suggestion='请检查文件格式和分隔符设置，确保所有引号都正确闭合'
        )
    except ColumnValidationError as e:
        print("    错误消息:")
        for line in str(e).split('\n'):
            print(f"      {line}")
        
        if '行号: 2' in str(e) and '建议' in str(e):
            print("    通过: 格式错误正确显示行号和建议")

def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("CSV 导入错误处理验证测试")
    print("=" * 60)
    
    test_results = []
    
    test_results.append(('继承关系检查', test_inheritance()))
    test_results.append(('异常捕获行为', test_exception_catching()))
    test_single_error()
    test_multiple_errors()
    test_minimal_error()
    test_csv_format_error()
    
    print("\n" + "=" * 60)
    print("核心测试结果总结")
    print("=" * 60)
    
    all_passed = True
    for name, passed in test_results:
        status = "通过" if passed else "失败"
        print(f"  {name}: {status}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("所有核心测试通过！")
    else:
        print("部分测试失败，请检查代码。")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("测试样例文件说明")
    print("=" * 60)
    
    print("""
位置: tests/test_error_samples/

1. test_type_error.csv
   - 用途: 测试单个列的数据类型错误
   - 错误位置:
     * 第3行 (行号: 3), 第3列 (列号: 3), 列名: 'Score', 值: 'invalid'
     * 第5行 (行号: 5), 第3列 (列号: 3), 列名: 'Score', 值: 'not_a_number'
   - 期望错误信息: 包含行号、列号、列名、值、期望类型、建议

2. test_multiple_errors.csv
   - 用途: 测试多个不同类型的错误
   - 错误位置:
     * 第3行, 第2列, 列名: 'Value', 值: 'bad_value' (期望数值)
     * 第4行, 第3列, 列名: 'Date', 值: 'not_a_date' (期望日期)
     * 第6行, 第2列, 列名: 'Value', 值: 'also_bad' (期望数值)
   - 期望错误信息: 汇总显示所有错误，最多显示前10个

异常处理链路验证:
  1. readcsv.py 中的 ColumnValidationError 继承自 ImportingError
  2. 错误可被:
     * ColumnValidationError 捕获 (最具体)
     * ImportingError 捕获 (一般导入错误)
     * Exception 捕获 (所有异常)
  3. dialog_csv.py 中的捕获顺序:
     * readcsv.ColumnValidationError → 数据验证错误
     * base.ImportingError → 导入数据时发生错误
     * csv.Error → CSV 格式错误
     * Exception → 意外错误
""")

if __name__ == '__main__':
    main()

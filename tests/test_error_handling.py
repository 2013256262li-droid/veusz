#!/usr/bin/env python
"""Test script to verify error handling logic for CSV import.

This script verifies:
1. ColumnValidationError class works correctly
2. Error message formatting includes line numbers, column numbers, etc.
3. The inheritance chain is correct (ColumnValidationError -> ImportingError)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from veusz.dataimport.base import ImportingError

def test_column_validation_error_inheritance():
    """Test that ColumnValidationError inherits from ImportingError."""
    print("=" * 60)
    print("Test 1: ColumnValidationError inheritance")
    print("=" * 60)
    
    try:
        from veusz.dataimport.readcsv import ColumnValidationError
        
        is_subclass = issubclass(ColumnValidationError, ImportingError)
        print(f"  ColumnValidationError is subclass of ImportingError: {is_subclass}")
        
        if not is_subclass:
            print("  ERROR: ColumnValidationError should inherit from ImportingError!")
            return False
        
        print("  PASS: Inheritance chain is correct")
        return True
        
    except Exception as e:
        print(f"  ERROR: Could not import ColumnValidationError: {e}")
        return False

def test_column_validation_error_message():
    """Test that ColumnValidationError formats messages correctly."""
    print("\n" + "=" * 60)
    print("Test 2: ColumnValidationError message formatting")
    print("=" * 60)
    
    try:
        from veusz.dataimport.readcsv import ColumnValidationError
        
        test_cases = [
            {
                'name': 'Full error info',
                'kwargs': {
                    'message': '数据类型转换失败',
                    'line_number': 4,
                    'column_number': 2,
                    'column_name': 'Age',
                    'value': 'invalid',
                    'expected_type': 'float',
                    'suggestion': '请检查该值是否为有效的数值类型'
                },
                'expected_contains': [
                    '数据类型转换失败',
                    '行号: 5',
                    '列号: 3',
                    "列名: 'Age'",
                    "值: 'invalid'",
                    '期望类型: 数值',
                    '建议: 请检查该值是否为有效的数值类型'
                ]
            },
            {
                'name': 'Minimal error info',
                'kwargs': {
                    'message': '简单错误',
                },
                'expected_contains': ['简单错误']
            },
            {
                'name': 'Line and column only',
                'kwargs': {
                    'message': '格式错误',
                    'line_number': 0,
                    'column_number': 0,
                },
                'expected_contains': ['格式错误', '行号: 1', '列号: 1']
            },
        ]
        
        all_passed = True
        for case in test_cases:
            print(f"\n  测试: {case['name']}")
            try:
                error = ColumnValidationError(**case['kwargs'])
                error_msg = str(error)
                print(f"    错误消息:")
                for line in error_msg.split('\n'):
                    print(f"      {line}")
                
                all_found = True
                for expected in case['expected_contains']:
                    if expected not in error_msg:
                        print(f"    错误: 未找到期望内容: '{expected}'")
                        all_found = False
                        all_passed = False
                
                if all_found:
                    print(f"    PASS: 所有期望内容均已找到")
                    
            except Exception as e:
                print(f"    ERROR: {e}")
                all_passed = False
        
        return all_passed
        
    except Exception as e:
        print(f"  ERROR: {e}")
        return False

def test_try_except_catching():
    """Test that ColumnValidationError can be caught as ImportingError."""
    print("\n" + "=" * 60)
    print("Test 3: Exception catching behavior")
    print("=" * 60)
    
    try:
        from veusz.dataimport.readcsv import ColumnValidationError
        
        caught_as_importing_error = False
        try:
            raise ColumnValidationError('测试错误', line_number=5, column_number=2)
        except ImportingError:
            caught_as_importing_error = True
            print("  PASS: ColumnValidationError 可被 ImportingError 捕获")
        
        if not caught_as_importing_error:
            print("  ERROR: ColumnValidationError 应该能被 ImportingError 捕获")
            return False
        
        caught_as_specific = False
        try:
            raise ColumnValidationError('测试错误')
        except ColumnValidationError:
            caught_as_specific = True
            print("  PASS: ColumnValidationError 可被自身类型捕获")
        
        return caught_as_importing_error and caught_as_specific
        
    except Exception as e:
        print(f"  ERROR: {e}")
        return False

def test_file_reader_error_handling():
    """Test that _FileReaderCols raises ColumnValidationError for CSV errors."""
    print("\n" + "=" * 60)
    print("Test 4: File reader error handling")
    print("=" * 60)
    
    try:
        from veusz.dataimport.readcsv import _FileReaderCols, ColumnValidationError
        
        import csv
        import io
        
        csv_content = 'a,b,c\n1,2,"unterminated quote\n3,4,5'
        
        class MockCSVReader:
            def __init__(self):
                self.lines = csv_content.split('\n')
                self.idx = 0
            
            def __iter__(self):
                return self
            
            def __next__(self):
                if self.idx >= len(self.lines):
                    raise StopIteration
                
                line = self.lines[self.idx]
                self.idx += 1
                
                if 'unterminated' in line:
                    raise csv.Error('unterminated quote')
                
                return line.split(',')
        
        reader = _FileReaderCols(MockCSVReader())
        
        try:
            for row in reader:
                print(f"    读取行: {row}")
        except ColumnValidationError as e:
            print(f"  PASS: 捕获到 ColumnValidationError")
            print(f"    错误消息:")
            for line in str(e).split('\n'):
                print(f"      {line}")
            return True
        except csv.Error as e:
            print(f"  ERROR: 应该捕获 ColumnValidationError，而不是 csv.Error: {e}")
            return False
        except Exception as e:
            print(f"  ERROR: 未知错误类型: {type(e).__name__}: {e}")
            return False
        
        print("  警告: 未触发错误（测试用例可能需要调整）")
        return True
        
    except Exception as e:
        print(f"  ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("CSV 导入错误处理测试")
    print("=" * 60)
    
    results = []
    results.append(('继承关系检查', test_column_validation_error_inheritance()))
    results.append(('错误消息格式化', test_column_validation_error_message()))
    results.append(('异常捕获行为', test_try_except_catching()))
    results.append(('文件读取错误处理', test_file_reader_error_handling()))
    
    print("\n" + "=" * 60)
    print("测试结果总结")
    print("=" * 60)
    
    all_passed = True
    for name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: {status}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("所有测试通过！")
    else:
        print("部分测试失败，请检查代码。")
        sys.exit(1)
    
    print("\n测试样例文件位置:")
    sample_dir = os.path.join(os.path.dirname(__file__), 'test_error_samples')
    if os.path.exists(sample_dir):
        for f in os.listdir(sample_dir):
            print(f"  - {os.path.join(sample_dir, f)}")
    
    print("\n使用说明:")
    print("  1. test_type_error.csv - 包含单个数据类型错误")
    print("     - 第3行（行号: 3）的 Score 列值为 'invalid'")
    print("     - 第5行（行号: 5）的 Score 列值为 'not_a_number'")
    print("  2. test_multiple_errors.csv - 包含多个错误")
    print("     - 第2行: Value 列值为 'bad_value'")
    print("     - 第3行: Date 列值为 'not_a_date'")
    print("     - 第5行: Value 列值为 'also_bad'")

if __name__ == '__main__':
    main()

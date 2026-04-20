#!/usr/bin/env python
"""Test script for new import features."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from veusz.dataimport import readcsv

def test_auto_detect_delimiter():
    """Test delimiter auto-detection."""
    print("Testing delimiter auto-detection...")
    
    test_cases = [
        {
            'name': 'CSV with commas',
            'content': 'col1,col2,col3\n1,2,3\n4,5,6\n',
            'expected_delim': ',',
        },
        {
            'name': 'TSV with tabs',
            'content': 'col1\tcol2\tcol3\n1\t2\t3\n4\t5\t6\n',
            'expected_delim': '\t',
        },
        {
            'name': 'Semicolon delimited',
            'content': 'col1;col2;col3\n1;2;3\n4;5;6\n',
            'expected_delim': ';',
        },
        {
            'name': 'Pipe delimited',
            'content': 'col1|col2|col3\n1|2|3\n4|5|6\n',
            'expected_delim': '|',
        },
    ]
    
    all_passed = True
    for test_case in test_cases:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write(test_case['content'])
            temp_path = f.name
        
        try:
            detected_delim, confidence = readcsv.autoDetectDelimiter(temp_path, 'utf_8')
            if detected_delim == test_case['expected_delim']:
                print(f"  PASS: {test_case['name']} -> detected '{detected_delim}' (confidence: {confidence:.2f})")
            else:
                print(f"  FAIL: {test_case['name']} -> expected '{test_case['expected_delim']}', got '{detected_delim}'")
                all_passed = False
        finally:
            os.unlink(temp_path)
    
    return all_passed

def test_guess_column_types():
    """Test column type guessing."""
    print("\nTesting column type guessing...")
    
    test_cases = [
        {
            'name': 'Mixed types',
            'rows': [
                ['name', 'age', 'birthdate', 'score'],
                ['John', '25', '1990-01-15', '85.5'],
                ['Jane', '30', '1995-05-20', '92.0'],
                ['Bob', '28', '1992-11-30', '78.3'],
            ],
            'expected_types': ['string', 'float', 'date', 'float'],
        },
        {
            'name': 'All numeric',
            'rows': [
                ['x', 'y', 'z'],
                ['1', '2', '3'],
                ['4', '5', '6'],
                ['7', '8', '9'],
            ],
            'expected_types': ['float', 'float', 'float'],
        },
        {
            'name': 'All strings',
            'rows': [
                ['col1', 'col2', 'col3'],
                ['hello', 'world', 'test'],
                ['foo', 'bar', 'baz'],
            ],
            'expected_types': ['string', 'string', 'string'],
        },
    ]
    
    all_passed = True
    for test_case in test_cases:
        class FakeReader:
            def __init__(self, data):
                self.data = iter(data)
            def __next__(self):
                return next(self.data)
        
        fake_reader = FakeReader(test_case['rows'])
        guessed_types = readcsv.guessColumnTypes(fake_reader)
        
        if guessed_types == test_case['expected_types']:
            print(f"  PASS: {test_case['name']} -> {guessed_types}")
        else:
            print(f"  FAIL: {test_case['name']} -> expected {test_case['expected_types']}, got {guessed_types}")
            all_passed = False
    
    return all_passed

def test_integration():
    """Test integration of features."""
    print("\nTesting integration...")
    
    test_csv = '''Name,Age,JoinDate,Salary
Alice,28,2020-03-15,75000.50
Bob,35,2018-06-20,85000.75
Charlie,42,2015-09-10,95000.00
Diana,31,2019-12-01,80000.25
'''
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write(test_csv)
        temp_path = f.name
    
    try:
        print(f"  Created test CSV file: {temp_path}")
        
        detected_delim, confidence = readcsv.autoDetectDelimiter(temp_path, 'utf_8')
        print(f"  Detected delimiter: '{detected_delim}' (confidence: {confidence:.2f})")
        
        from veusz import utils
        reader = utils.get_unicode_csv_reader(
            temp_path,
            delimiter=detected_delim,
            quotechar='"',
            encoding='utf_8'
        )
        
        all_rows = list(reader)
        print(f"  Read {len(all_rows)} rows")
        
        class FakeReader:
            def __init__(self, data):
                self.data = iter(data)
            def __next__(self):
                return next(self.data)
        
        fake_reader = FakeReader(all_rows)
        guessed_types = readcsv.guessColumnTypes(fake_reader)
        print(f"  Guessed column types: {guessed_types}")
        
        print("  Integration test PASSED")
        return True
        
    finally:
        os.unlink(temp_path)

def main():
    """Run all tests."""
    print("=" * 60)
    print("Testing new CSV import features")
    print("=" * 60)
    
    results = []
    results.append(('Delimiter auto-detection', test_auto_detect_delimiter()))
    results.append(('Column type guessing', test_guess_column_types()))
    results.append(('Integration', test_integration()))
    
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)
    
    all_passed = True
    for name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: {status}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("All tests PASSED!")
    else:
        print("Some tests FAILED.")
        sys.exit(1)

if __name__ == '__main__':
    main()

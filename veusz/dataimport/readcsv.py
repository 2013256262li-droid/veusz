#    Copyright (C) 2006 Jeremy S. Sanders
#    Email: Jeremy Sanders <jeremy@jeremysanders.net>
#
#    This file is part of Veusz.
#
#    Veusz is free software: you can redistribute it and/or modify it
#    under the terms of the GNU General Public License as published by
#    the Free Software Foundation, either version 2 of the License, or
#    (at your option) any later version.
#
#    Veusz is distributed in the hope that it will be useful, but
#    WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
#    General Public License for more details.
#
#    You should have received a copy of the GNU General Public License
#    along with Veusz. If not, see <https://www.gnu.org/licenses/>.
#
##############################################################################

"""This module contains routines for importing CSV data files
in an easy-to-use manner."""

import re
import csv
import numpy as N

from .base import ImportingError
from .. import datasets
from .. import utils
from .. import qtall as qt

class ColumnValidationError(ImportingError):
    """Error raised when column validation fails with detailed information."""
    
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

class _FileReaderCols:
    """Read a CSV file in rows. This acts as an iterator.

    This is a very simple wrapper around the csv module
    """

    def __init__(self, csvreader):
        self.csvreader = csvreader
        self.maxlen = 0
        self.line = 1

    def __iter__(self):
        return self

    def __next__(self):
        """Return next row."""
        try:
            row = next(self.csvreader)
        except csv.Error as e:
            full_message = _("CSV格式错误: %s") % str(e)
            raise ColumnValidationError(
                message=full_message,
                line_number=self.line - 1,
                value=None,
                suggestion=_("请检查文件格式和分隔符设置，确保引号正确闭合")
            )

        self.line += 1

        # add blank columns up to maximum previously read
        self.maxlen = max(self.maxlen, len(row))
        row = row + ['']*(self.maxlen - len(row))

        return row

class _FileReaderRows:
    """Read a CSV file in columns. This acts as an iterator.

    This means we have to read the whole file in, then return cols :-(
    """

    def __init__(self, csvreader):
        self.data = []
        self.maxlength = 0

        lineno = 1
        try:
            for line in csvreader:
                self.maxlength = max(self.maxlength, len(line))
                self.data.append(line)
                lineno += 1
        except csv.Error as e:
            full_message = _("CSV格式错误: %s") % str(e)
            raise ColumnValidationError(
                message=full_message,
                line_number=lineno - 1,
                value=None,
                suggestion=_("请检查文件格式和分隔符设置，确保引号正确闭合")
            )

        self.counter = 0

    def __iter__(self):
        return self

    def __next__(self):
        """Return the next column."""

        if self.counter == self.maxlength:
            raise StopIteration

        # probably is a better way to do this
        retn = []
        for row in self.data:
            if self.counter >= len(row):
                retn.append('')
            else:
                retn.append(row[self.counter])

        self.counter += 1
        return retn

# list of codes which can be added to column descriptors
typecodes = (
    ('(string)', 'string'),
    ('(text)', 'string'),
    ('(date)', 'date'),
    ('(time)', 'date'),
    ('(float)', 'float'),
    ('(numeric)', 'float'),
    ('(number)', 'float'),
)

class _NextValue(Exception):
    """A class to be raised to move to next value."""

def autoDetectDelimiter(filename, encoding='utf_8', sample_lines=20):
    """Automatically detect CSV delimiter from file content.
    
    Returns:
        tuple: (delimiter, confidence) where confidence is 0-1
    """
    import csv
    
    common_delimiters = [',', '\t', ';', '|', ':', ' ']
    
    try:
        with utils.openEncoding(filename, encoding) as f:
            sample = []
            for i in range(sample_lines):
                try:
                    line = next(f)
                    if line.strip():
                        sample.append(line)
                except StopIteration:
                    break
        
        if not sample:
            return (',', 0.0)
        
        sample_text = '\n'.join(sample)
        
        try:
            sniffer = csv.Sniffer()
            dialect = sniffer.sniff(sample_text)
            return (dialect.delimiter, 0.9)
        except csv.Error:
            pass
        
        delimiter_counts = {}
        for delim in common_delimiters:
            counts = []
            for line in sample:
                if delim in line:
                    counts.append(line.count(delim))
            
            if counts:
                avg_count = sum(counts) / len(counts)
                variance = sum((c - avg_count) ** 2 for c in counts) / len(counts)
                consistency = 1.0 / (1.0 + variance)
                confidence = min(avg_count / 5.0, 1.0) * consistency
                delimiter_counts[delim] = confidence
        
        if delimiter_counts:
            best_delim = max(delimiter_counts.keys(), key=lambda d: delimiter_counts[d])
            return (best_delim, delimiter_counts[best_delim])
        
        return (',', 0.0)
        
    except (IOError, UnicodeError):
        return (',', 0.0)

def guessColumnTypes(reader, num_rows=10):
    """Guess data types for each column based on sample data.
    
    Returns:
        list: List of guessed types ('float', 'date', 'string') for each column
    """
    rows = []
    try:
        for i in range(num_rows):
            row = next(reader)
            rows.append(row)
    except StopIteration:
        pass
    
    if not rows:
        return []
    
    num_cols = max(len(row) for row in rows)
    column_types = []
    
    for col in range(num_cols):
        type_votes = {'float': 0, 'date': 0, 'string': 0}
        
        for row in rows:
            if col < len(row):
                val = row[col].strip()
                if not val:
                    continue
                
                try:
                    float(val.replace(',', '.'))
                    type_votes['float'] += 1
                    continue
                except ValueError:
                    pass
                
                date_patterns = [
                    r'\d{4}-\d{2}-\d{2}',
                    r'\d{2}/\d{2}/\d{4}',
                    r'\d{2}/\d{2}/\d{2}',
                    r'\d{2}-\d{2}-\d{4}',
                ]
                import re
                is_date = False
                for pattern in date_patterns:
                    if re.match(pattern, val):
                        is_date = True
                        break
                
                if is_date:
                    type_votes['date'] += 1
                else:
                    type_votes['string'] += 1
        
        total = sum(type_votes.values())
        if total == 0:
            column_types.append('unknown')
        else:
            best_type = max(type_votes.keys(), key=lambda t: type_votes[t])
            if type_votes[best_type] / total > 0.5:
                column_types.append(best_type)
            else:
                column_types.append('string')
    
    return column_types

class ReadCSV:
    """A class to import data from CSV files."""

    def __init__(self, params):
        """Initialise the reader.
        params is a ParamsCSV object
        """

        self.params = params
        self.numericlocale = qt.QLocale(params.numericlocale)
        self.datere = re.compile(
            utils.dateStrToRegularExpression(params.dateformat))

        # created datasets. Each name is associated with a list
        self.data = {}
        
        # track current line number for error reporting
        self._current_line_number = 0
        
        # collect validation errors for detailed reporting
        self._validation_errors = []
        
        # track data row count (excluding headers)
        self._data_row_count = 0

    def _generateName(self, column):
        """Generate a name for a column."""
        if self.params.readrows:
            prefix = 'row'
        else:
            prefix = 'col'

        name = '%s%s%i%s' % (
            self.params.prefix, prefix, column+1, self.params.suffix)
        return name

    def _getNameAndColType(self, colnum, colval):
        """Get column name and type."""

        name = colval.strip()

        if name in ('+', '-', '+-'):
            # loop to find previous valid column
            prevcol = colnum - 1
            while prevcol >= 0:
                if prevcol not in self.colnames:
                    break
                n = self.colnames[prevcol]
                if len(n) > 0 and n[-1] not in "+-":
                    # we add a \0 here so that there's no chance of the user
                    # using this as a column name
                    name = n + '\0' + name

                    if self.coltypes[prevcol] == 'unknown':
                        # force previous column to float if this
                        # column is an error bar
                        self.coltypes[prevcol] = 'float'
                    elif self.coltypes[prevcol] != 'float':
                        # we can't treat this as an error bar if the
                        # previous column is not numeric
                        break

                    return 'float', name
                prevcol -= 1

            # did not find anything
            name = self._generateName(colnum)

        # examine whether object type is at end of name
        # convert, and remove, if is
        dtype = 'unknown'
        for codename, codetype in typecodes:
            if name[-len(codename):] == codename:
                dtype = codetype
                name = name[:-len(codename)].strip()
                break
        return dtype, self.params.prefix + name + self.params.suffix

    def _setNameAndType(self, colnum, colname, coltype):
        """Set a name for column number given column name and type."""
        while colnum >= len(self.coltypes):
            self.coltypes.append('')

        if colname in self.nametypes:
            # if there is an existing dataset with the same name,
            # ensure there is consistency of type
            coltype = self.nametypes[colname]
        else:
            self.nametypes[colname] = coltype

        self.coltypes[colnum] = coltype
        self.colnames[colnum] = colname
        self.colignore[colnum] = self.params.headerignore
        self.colblanks[colnum] = 0
        if colname not in self.data:
            self.data[colname] = []

    def _guessType(self, val):
        """Guess type for new dataset."""
        v, ok = self.numericlocale.toDouble(val)
        if ok:
            return 'float'
        m = self.datere.match(val)
        try:
            utils.dateREMatchToDate(m)
            return 'date'
        except ValueError:
            return 'string'

    def _newValueInBlankColumn(self, colnum, col):
        """Handle occurance of new data value in previously blank column.
        """

        if self.params.headermode == '1st':
            # just use name of column as title in 1st header mode
            coltype, name = self._getNameAndColType(colnum, col)
            self._setNameAndType(colnum, name.strip(), coltype)
            raise _NextValue()
        elif self.params.headermode == 'none':
            # no header, so just start a new data set
            dtype = self._guessType(col)
            self._setNameAndType(
                colnum, self._generateName(colnum), dtype)
        else:
            # see whether it looks like data, not a header
            dtype = self._guessType(col)
            if dtype == 'string':
                # use text as dataset name
                coltype, name = self._getNameAndColType(colnum, col)
                self._setNameAndType(colnum, name.strip(), coltype)
                raise _NextValue()
            else:
                # use guessed data type and generated name
                self._setNameAndType(
                    colnum, self._generateName(colnum), dtype)

    def _newUnknownDataValue(self, colnum, col):
        """Process data value if data type is unknown.
        """

        # blank value
        if col.strip() == '':
            if self.params.blanksaredata:
                # keep track of blanks above autodetected data
                self.colblanks[colnum] += 1
            # skip back to next value
            raise _NextValue()

        # guess type from data value
        dtype = self._guessType(col)
        self.nametypes[self.colnames[colnum]] = dtype
        self.coltypes[colnum] = dtype

        # add back on blanks if necessary with correct format
        for i in range(self.colblanks[colnum]):
            d = (N.nan, '')[dtype == 'string']
            self.data[self.colnames[colnum]].append(d)
        self.colblanks[colnum] = 0

    def _handleFailedConversion(self, colnum, col):
        """If conversion from text to data type fails.
        
        Records detailed error information for later reporting.
        """
        col_name = self.colnames.get(colnum, _("未知列"))
        col_type = self.coltypes[colnum] if colnum < len(self.coltypes) else 'unknown'
        
        if col.strip() == '':
            if self.params.blanksaredata:
                self.data[self.colnames[colnum]].append(N.nan)
            return
        
        error_info = {
            'line_number': self._current_line_number,
            'column_number': colnum,
            'column_name': col_name,
            'value': col,
            'expected_type': col_type,
        }
        
        if self.params.headermode == '1st':
            suggestion = _("请检查该值是否为有效的%s类型，或将表头模式更改为'多行'模式") % {
                'float': _('数值'),
                'date': _('日期'),
                'string': _('文本')
            }.get(col_type, _('数据'))
            
            error_info['suggestion'] = suggestion
            error_info['message'] = _("数据类型转换失败")
            self._validation_errors.append(error_info)
            
            self.data[self.colnames[colnum]].append(N.nan)
        else:
            suggestion = _("该值被识别为新的表头。如果这是数据值，请检查数据类型设置")
            error_info['suggestion'] = suggestion
            error_info['message'] = _("数据类型不匹配，已识别为新表头")
            self._validation_errors.append(error_info)
            
            coltype, name = self._getNameAndColType(colnum, col)
            self._setNameAndType(colnum, name.strip(), coltype)

    def _handleVal(self, colnum, col):
        """Handle a value from the file.
        colnum: number of column
        col: data value
        """

        if colnum not in self.colnames:
            # ignore blanks
            if col.strip() == '':
                return
            # process value
            self._newValueInBlankColumn(colnum, col)

        # ignore lines after headers
        if self.colignore[colnum] > 0:
            self.colignore[colnum] -= 1
            return

        # process value if data type unknown
        if self.coltypes[colnum] == 'unknown':
            self._newUnknownDataValue(colnum, col)

        ctype = self.coltypes[colnum]
        try:
            # convert text to data type of column
            if ctype == 'float':
                v, ok = self.numericlocale.toDouble(col)
                if not ok:
                    raise ValueError
            elif ctype == 'date':
                m = self.datere.match(col)
                v = utils.dateREMatchToDate(m)
            elif ctype == 'string':
                v = col
            else:
                raise RuntimeError("Invalid type in CSV reader")

        except ValueError:
            self._handleFailedConversion(colnum, col)

        else:
            # conversion succeeded - append number to data
            self.data[self.colnames[colnum]].append(v)

    def readData(self):
        """Read the data into the document."""

        par = self.params

        # open the csv file
        csvf = utils.get_unicode_csv_reader(
            par.filename,
            delimiter=par.delimiter,
            quotechar=par.textdelimiter,
            skipinitialspace=par.skipwhitespace,
            encoding=par.encoding )

        # make in iterator for the file
        if par.readrows:
            it = _FileReaderRows(csvf)
        else:
            it = _FileReaderCols(csvf)

        # ignore rows (at top), if requested
        for i in range(par.rowsignore):
            try:
                next(it)
                self._current_line_number += 1
            except StopIteration:
                return

        # dataset names for each column
        self.colnames = {}
        # type of column (float, string or date)
        self.coltypes = []
        # type of names of columns
        self.nametypes = {}
        # ignore lines after headers
        self.colignore = {}
        # keep track of how many blank values before 1st data for auto
        # type detection
        self.colblanks = {}

        # iterate over each line (or column)
        while True:
            try:
                line = next(it)
                self._current_line_number += 1
            except StopIteration:
                break
            except ColumnValidationError:
                raise

            # iterate over items on line
            for colnum, col in enumerate(line):
                try:
                    self._handleVal(colnum, col)
                except _NextValue:
                    pass
        
        # After reading all data, check for validation errors
        if self._validation_errors:
            self._raiseValidationErrors()

    def _raiseValidationErrors(self):
        """Raise a comprehensive error with all validation details."""
        if not self._validation_errors:
            return
        
        if len(self._validation_errors) == 1:
            err = self._validation_errors[0]
            raise ColumnValidationError(
                message=err.get('message', _("数据验证错误")),
                line_number=err.get('line_number'),
                column_number=err.get('column_number'),
                column_name=err.get('column_name'),
                value=err.get('value'),
                expected_type=err.get('expected_type'),
                suggestion=err.get('suggestion')
            )
        else:
            error_lines = [_("发现 %d 个数据验证错误:") % len(self._validation_errors)]
            error_lines.append("")
            
            for i, err in enumerate(self._validation_errors[:10]):
                line_info = []
                if err.get('line_number') is not None:
                    line_info.append(_("行%d") % (err['line_number'] + 1))
                if err.get('column_number') is not None:
                    line_info.append(_("列%d") % (err['column_number'] + 1))
                if err.get('column_name'):
                    line_info.append("'%s'" % err['column_name'])
                
                location = ", ".join(line_info) if line_info else _("未知位置")
                
                msg_parts = [_("错误 %d: [%s]") % (i + 1, location)]
                if err.get('value'):
                    msg_parts.append(_("值: '%s'") % err['value'])
                if err.get('message'):
                    msg_parts.append(err['message'])
                
                error_lines.append("  " + " ".join(msg_parts))
            
            if len(self._validation_errors) > 10:
                error_lines.append("  ... " + _("还有 %d 个错误未显示") % (len(self._validation_errors) - 10))
            
            error_lines.append("")
            error_lines.append(_("建议: 请检查分隔符设置、表头模式和数据格式是否正确"))
            
            full_message = "\n".join(error_lines)
            raise base.ImportingError(full_message)

    def setData(self, outmap, linkedfile=None):
        """Set the read-in datasets in the dict outmap."""

        for name in self.data:
            # skip error data here, they are used below
            # error data name contains \0
            if name.find('\0') >= 0:
                continue

            # get data and errors (if any)
            data = []
            for k in (name, name+'\0+-', name+'\0+', name+'\0-'):
                data.append( self.data.get(k, None) )

            # make them have a maximum length by adding NaNs
            maxlen = max([len(x) for x in data if x is not None])
            for i in range(len(data)):
                if data[i] is not None and len(data[i]) < maxlen:
                    data[i] = N.concatenate(
                        ( data[i], N.zeros(maxlen-len(data[i]))*N.nan ) )

            # create dataset
            dstype = self.nametypes[name]
            if dstype == 'string':
                ds = datasets.DatasetText(data=data[0], linked=linkedfile)
            elif dstype == 'date':
                ds = datasets.DatasetDateTime(data=data[0], linked=linkedfile)
            else:
                ds = datasets.Dataset(
                    data=data[0], serr=data[1], perr=data[2], nerr=data[3],
                    linked=linkedfile)

            outmap[name] = ds

        return sorted(outmap)

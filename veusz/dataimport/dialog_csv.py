#    Copyright (C) 2013 Jeremy S. Sanders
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

import csv

from .. import qtall as qt
from ..dialogs import importdialog, veuszdialog
from .. import utils
from .. import setting
from . import defn_csv
from . import base
from . import readcsv

def _(text, disambiguation=None, context="Import_CSV"):
    return qt.QCoreApplication.translate(context, text, disambiguation)

csv_delimiters = [',', '{tab}', '{space}', '|', ':', ';']
csv_text_delimiters = ['"', "'"]
csv_locales = [_('System'), _('English'), _('European')]

csv_delimiter_map = {
    '{tab}': '\t',
    '{space}': ' '
}

csv_delimiter_reverse_map = {
    '\t': '{tab}',
    ' ': '{space}',
    ',': ',',
    ';': ';',
    '|': '|',
    ':': ':',
}

def csvLocaleIndexToLocale(idx):
    """Convert index to text locale."""
    return (qt.QLocale().name(), 'en_US', 'de_DE')[idx]

def csvLocaleToLocaleIndex(locale_str):
    """Convert locale string to index."""
    if locale_str == 'en_US':
        return 1
    elif locale_str == 'de_DE':
        return 2
    else:
        return 0

class ImportValidationError(Exception):
    """Error raised during import validation with detailed information."""
    
    def __init__(self, message, row=None, column=None, value=None, suggestion=None):
        self.message = message
        self.row = row
        self.column = column
        self.value = value
        self.suggestion = suggestion
        super().__init__(self._format_message())
    
    def _format_message(self):
        parts = [self.message]
        if self.row is not None:
            parts.append(_("行: %d") % (self.row + 1))
        if self.column is not None:
            parts.append(_("列: %d") % (self.column + 1))
        if self.value is not None:
            parts.append(_("值: '%s'") % self.value)
        if self.suggestion:
            parts.append(_("建议: %s") % self.suggestion)
        return '\n'.join(parts)

class ImportTabCSV(importdialog.ImportTab):
    """For importing data from CSV files."""

    resource = 'import_csv.ui'
    filetypes = ('.csv', '.tsv')
    filefilter = _('CSV files')

    SETTINGS_KEY = 'import_csv_settings'
    
    def loadUi(self):
        """Load user interface and setup panel."""
        importdialog.ImportTab.loadUi(self)
        self.csvhelpbutton.clicked.connect(self.slotHelp)
        self.csvdelimitercombo.editTextChanged.connect(
            self.dialog.slotUpdatePreview)
        self.csvskipwhitespacecheck.stateChanged.connect(
            self.dialog.slotUpdatePreview)
        self.csvtextdelimitercombo.editTextChanged.connect(
            self.dialog.slotUpdatePreview)
        self.csvdelimitercombo.default = csv_delimiters
        self.csvtextdelimitercombo.default = csv_text_delimiters
        self.csvdatefmtcombo.default = [
            'YYYY-MM-DD|T|hh:mm:ss',
            'DD/MM/YY| |hh:mm:ss',
            'M/D/YY| |hh:mm:ss'
        ]
        self.csvnumfmtcombo.defaultlist = csv_locales
        self.csvheadermodecombo.defaultlist = [_('Multiple'), _('1st row'), _('None')]
        self.csvdirectioncombo.defaultlist = [_('Columns'), _('Rows')]
        
        self._last_filename = None
        self._auto_detect_enabled = True
        self._loadSavedSettings()

    def _loadSavedSettings(self):
        """Load saved import settings from settingdb."""
        saved = setting.settingdb.get(self.SETTINGS_KEY, {})
        
        if saved.get('delimiter'):
            delim = saved['delimiter']
            if delim in csv_delimiter_reverse_map:
                self.csvdelimitercombo.setEditText(csv_delimiter_reverse_map[delim])
            else:
                self.csvdelimitercombo.setEditText(delim)
        
        if 'skipwhitespace' in saved:
            self.csvskipwhitespacecheck.setChecked(saved['skipwhitespace'])
        
        if saved.get('textdelimiter'):
            self.csvtextdelimitercombo.setEditText(saved['textdelimiter'])
        
        if 'direction' in saved:
            self.csvdirectioncombo.setCurrentIndex(saved['direction'])
        
        if 'headerignore' in saved:
            self.csvignorehdrspin.setValue(saved['headerignore'])
        
        if 'rowsignore' in saved:
            self.csvignoretopspin.setValue(saved['rowsignore'])
        
        if 'blanksaredata' in saved:
            self.csvblanksdatacheck.setChecked(saved['blanksaredata'])
        
        if 'numericlocale' in saved:
            idx = csvLocaleToLocaleIndex(saved['numericlocale'])
            self.csvnumfmtcombo.setCurrentIndex(idx)
        
        if saved.get('dateformat'):
            self.csvdatefmtcombo.setEditText(saved['dateformat'])
        
        if 'headermode' in saved:
            self.csvheadermodecombo.setCurrentIndex(saved['headermode'])

    def _saveCurrentSettings(self):
        """Save current import settings to settingdb."""
        settings = {
            'delimiter': self.getCSVDelimiter(),
            'skipwhitespace': self.csvskipwhitespacecheck.isChecked(),
            'textdelimiter': str(self.csvtextdelimitercombo.currentText()),
            'direction': self.csvdirectioncombo.currentIndex(),
            'headerignore': self.csvignorehdrspin.value(),
            'rowsignore': self.csvignoretopspin.value(),
            'blanksaredata': self.csvblanksdatacheck.isChecked(),
            'numericlocale': csvLocaleIndexToLocale(self.csvnumfmtcombo.currentIndex()),
            'dateformat': self.csvdatefmtcombo.currentText(),
            'headermode': self.csvheadermodecombo.currentIndex(),
        }
        setting.settingdb[self.SETTINGS_KEY] = settings

    def reset(self):
        """Reset controls to saved settings or defaults."""
        self._loadSavedSettings()
        
        if not setting.settingdb.get(self.SETTINGS_KEY):
            self.csvdelimitercombo.setEditText(",")
            self.csvskipwhitespacecheck.setChecked(False)
            self.csvtextdelimitercombo.setEditText('"')
            self.csvdirectioncombo.setCurrentIndex(0)
            self.csvignorehdrspin.setValue(0)
            self.csvignoretopspin.setValue(0)
            self.csvblanksdatacheck.setChecked(False)
            self.csvnumfmtcombo.setCurrentIndex(0)
            self.csvdatefmtcombo.setEditText(
                defn_csv.ImportParamsCSV.defaults['dateformat'])
            self.csvheadermodecombo.setCurrentIndex(0)
        
        self._last_filename = None
        self._auto_detect_enabled = True

    def slotHelp(self):
        """Asked for help."""
        d = veuszdialog.VeuszDialog(self.dialog.mainwindow, 'importhelpcsv.ui')
        self.dialog.mainwindow.showDialog(d)

    def getCSVDelimiter(self):
        """Get CSV delimiter, converting friendly names."""
        delim = str( self.csvdelimitercombo.text() )
        if delim in csv_delimiter_map:
            delim = csv_delimiter_map[delim]
        return delim

    def _autoDetectDelimiterIfNeeded(self, filename, encoding):
        """Auto-detect delimiter if this is a new file and auto-detect is enabled."""
        if filename != self._last_filename and self._auto_detect_enabled:
            self._last_filename = filename
            
            if filename and filename != '{clipboard}':
                detected_delim, confidence = readcsv.autoDetectDelimiter(filename, encoding)
                
                if confidence > 0.3:
                    if detected_delim in csv_delimiter_reverse_map:
                        display_delim = csv_delimiter_reverse_map[detected_delim]
                    else:
                        display_delim = detected_delim
                    
                    current_delim = self.getCSVDelimiter()
                    if current_delim != detected_delim:
                        self.csvdelimitercombo.setEditText(display_delim)
                        return True
        
        return False

    def doPreview(self, filename, encoding):
        """CSV preview - show first few rows with enhanced information."""

        t = self.previewtablecsv
        
        t.setUpdatesEnabled(False)
        try:
            t.verticalHeader().show()
            t.horizontalHeader().show()
            t.horizontalHeader().setStretchLastSection(False)
            t.clear()
            t.setColumnCount(0)
            t.setRowCount(0)
            t.horizontalHeader().setSectionResizeMode(qt.QHeaderView.ResizeMode.Interactive)

            if not filename or filename == '{clipboard}':
                return False

            if self._autoDetectDelimiterIfNeeded(filename, encoding):
                return True

            try:
                delimiter = self.getCSVDelimiter()
                textdelimiter = str(self.csvtextdelimitercombo.currentText())
            except UnicodeEncodeError:
                return False

            if len(delimiter) != 1 or len(textdelimiter) != 1:
                return False

            skipwhitespace = self.csvskipwhitespacecheck.isChecked()

            try:
                reader = utils.get_unicode_csv_reader(
                    filename,
                    delimiter=delimiter,
                    quotechar=textdelimiter,
                    skipinitialspace=skipwhitespace,
                    encoding=encoding)

                rows = []
                all_rows_for_type_guess = []
                numcols = 0
                try:
                    for i in range(20):
                        row = next(reader)
                        if i < 10:
                            rows.append(row)
                        all_rows_for_type_guess.append(row)
                        numcols = max(numcols, len(row))
                    if len(all_rows_for_type_guess) >= 10:
                        rows.append(['…'])
                        numcols = max(numcols, 1)
                except StopIteration:
                    pass
                numrows = len(rows)

                column_types = []
                if all_rows_for_type_guess:
                    class FakeReader:
                        def __init__(self, data):
                            self.data = iter(data)
                        def __next__(self):
                            return next(self.data)
                    
                    fake_reader = FakeReader(all_rows_for_type_guess)
                    column_types = readcsv.guessColumnTypes(fake_reader)

            except (EnvironmentError, UnicodeError, csv.Error) as e:
                error_item = qt.QTableWidgetItem(_("无法读取文件: %s") % str(e))
                error_item.setForeground(qt.QColor(255, 0, 0))
                t.setColumnCount(1)
                t.setRowCount(1)
                t.setItem(0, 0, error_item)
                return False

            header_labels = []
            for c in range(numcols):
                if c < len(column_types):
                    type_name = column_types[c]
                    type_display = {
                        'float': _('数值'),
                        'date': _('日期'),
                        'string': _('文本'),
                        'unknown': _('未知')
                    }.get(type_name, type_name)
                    header_labels.append(_("列%d (%s)") % (c + 1, type_display))
                else:
                    header_labels.append(_("列%d") % (c + 1))
            
            t.setColumnCount(numcols)
            t.setRowCount(numrows)
            t.setHorizontalHeaderLabels(header_labels)

            for r in range(numrows):
                for c in range(numcols):
                    if c < len(rows[r]):
                        value = rows[r][c]
                        item = qt.QTableWidgetItem(value)
                        
                        if c < len(column_types) and r < len(all_rows_for_type_guess):
                            col_type = column_types[c]
                            if col_type == 'float':
                                try:
                                    float(value.replace(',', '.'))
                                    item.setForeground(qt.QColor(0, 100, 0))
                                except ValueError:
                                    if value.strip():
                                        item.setForeground(qt.QColor(255, 100, 0))
                            elif col_type == 'date':
                                item.setForeground(qt.QColor(0, 0, 150))
                        
                        t.setItem(r, c, item)

            return True
        finally:
            t.setUpdatesEnabled(True)

    def _validateImportData(self, params):
        """Validate import data before actual import.
        
        Returns:
            tuple: (is_valid, list_of_warnings)
        """
        warnings = []
        
        try:
            test_reader = utils.get_unicode_csv_reader(
                params.filename,
                delimiter=params.delimiter,
                quotechar=params.textdelimiter,
                skipinitialspace=params.skipwhitespace,
                encoding=params.encoding)
            
            row_count = 0
            col_counts = []
            
            for row_num, row in enumerate(test_reader):
                row_count += 1
                col_counts.append(len(row))
                
                if row_count > 100:
                    break
            
            if row_count == 0:
                return False, [_("文件为空或无法读取任何行")]
            
            if col_counts:
                avg_cols = sum(col_counts) / len(col_counts)
                variance = sum((c - avg_cols) ** 2 for c in col_counts) / len(col_counts)
                if variance > 2:
                    warnings.append(_("警告：部分行的列数不一致，可能导致数据导入错误"))
        
        except Exception as e:
            return False, [_("验证失败: %s") % str(e)]
        
        return True, warnings

    def doImport(self, doc, filename, linked, encoding, prefix, suffix, tags):
        """Import from CSV file with enhanced validation and error handling."""

        self._saveCurrentSettings()

        inrows = self.csvdirectioncombo.currentIndex() == 1

        try:
            delimiter = self.getCSVDelimiter()
            textdelimiter = str(self.csvtextdelimitercombo.currentText())
        except UnicodeEncodeError:
            qt.QMessageBox.warning(self, _("Veusz"), _("分隔符或文本分隔符包含无效字符"))
            return

        skipwhitespace = self.csvskipwhitespacecheck.isChecked()
        numericlocale = csvLocaleIndexToLocale(
            self.csvnumfmtcombo.currentIndex() )
        headerignore = self.csvignorehdrspin.value()
        rowsignore = self.csvignoretopspin.value()
        blanksaredata = self.csvblanksdatacheck.isChecked()
        dateformat = self.csvdatefmtcombo.currentText()
        headermode = ('multi', '1st', 'none')[
            self.csvheadermodecombo.currentIndex()]

        params = defn_csv.ImportParamsCSV(
            filename=filename,
            readrows=inrows,
            encoding=encoding,
            delimiter=delimiter,
            skipwhitespace=skipwhitespace,
            textdelimiter=textdelimiter,
            headerignore=headerignore,
            rowsignore=rowsignore,
            blanksaredata=blanksaredata,
            numericlocale=numericlocale,
            dateformat=dateformat,
            headermode=headermode,
            prefix=prefix, suffix=suffix,
            tags=tags,
            linked=linked,
        )

        if filename != '{clipboard}':
            is_valid, warnings = self._validateImportData(params)
            
            if not is_valid:
                error_msg = '\n'.join(warnings)
                qt.QMessageBox.warning(self, _("导入验证失败"), error_msg)
                return
            
            if warnings:
                warning_msg = '\n'.join(warnings) + '\n\n' + _("是否继续导入？")
                reply = qt.QMessageBox.question(
                    self, _("导入警告"), warning_msg,
                    qt.QMessageBox.StandardButton.Yes | qt.QMessageBox.StandardButton.No,
                    qt.QMessageBox.StandardButton.No)
                
                if reply != qt.QMessageBox.StandardButton.Yes:
                    return

        try:
            op = defn_csv.OperationDataImportCSV(params)

            doc.applyOperation(op)

            utils.feedback.importcts['csv'] += 1

        except readcsv.ColumnValidationError as e:
            error_msg = _("数据验证错误:\n\n%s") % str(e)
            qt.QMessageBox.warning(self, _("Veusz 数据验证错误"), error_msg)
            return
        except base.ImportingError as e:
            error_msg = _("导入数据时发生错误:\n\n%s") % str(e)
            qt.QMessageBox.warning(self, _("Veusz 导入错误"), error_msg)
            return
        except csv.Error as e:
            error_msg = _("CSV 格式错误:\n\n%s\n\n建议检查分隔符和文本分隔符设置") % str(e)
            qt.QMessageBox.warning(self, _("Veusz CSV 错误"), error_msg)
            return
        except Exception as e:
            error_msg = _("导入过程中发生意外错误:\n\n%s") % str(e)
            qt.QMessageBox.warning(self, _("Veusz 错误"), error_msg)
            return

        lines = self.dialog.retnDatasetInfo(op.outnames, linked, filename)

        t = self.previewtablecsv
        t.verticalHeader().hide()
        t.horizontalHeader().hide()
        t.horizontalHeader().setStretchLastSection(True)

        t.clear()
        t.setColumnCount(1)
        t.setRowCount(len(lines))
        for i, l in enumerate(lines):
            item = qt.QTableWidgetItem(l)
            t.setItem(i, 0, item)

importdialog.registerImportTab(_('CS&V'), ImportTabCSV)

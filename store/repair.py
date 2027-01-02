from openpyxl.utils import get_column_letter, quote_sheetname
from openpyxl.workbook.defined_name import DefinedName

from logic.template import (LIST_ROWS, ROWS, add_check, check_for, write_functions_sheet, write_info_keys,
                            write_info_sheet, write_log_sheet, write_settings_sheet, write_trainings_sheet)
from model import schema
from model.club_file import heading_columns, read_info, sheet_rows
from model.club_settings import SETTINGS_COLUMNS, read_settings
from model.columns import normalize
from store.sheet import last_used_row

# Excel on phones, Google Sheets and LibreOffice sometimes drop dropdowns, checks or names. Before every save the
# app puts back what the standard needs; own columns, own checks and the data of the club stay as they are.


def repair(book, member_sheet):
    repair_columns(book, member_sheet)

    for title, write in ((schema.FUNCTIONS_SHEET, write_functions_sheet),
                         (schema.SETTINGS_SHEET, lambda sheet: write_settings_sheet(sheet, None)),
                         (schema.LOG_SHEET, write_log_sheet)):
        if title not in book.sheetnames:
            write(book.create_sheet(title))
    if schema.INFO_SHEET not in book.sheetnames:
        write_info_sheet(book.create_sheet(schema.INFO_SHEET))
    else:
        info = read_info(book)
        missing = [key for key in (schema.SCHEMA_KEY, schema.FILE_ID_KEY) if key not in info]
        if missing:
            sheet = book[schema.INFO_SHEET]
            write_info_keys(sheet, last_used_row(sheet) + 2, missing)

    for name, letter in schema.VALUE_LISTS:
        add_list_name(book, name, letter)
    repair_trainings(book)


# the name of a list in the settings sheet, used by the dropdowns
def add_list_name(book, name, letter):
    if name not in book.defined_names:
        reference = quote_sheetname(schema.SETTINGS_SHEET) + "!$" + letter + "$2:$" + letter + "$" + str(LIST_ROWS + 1)
        book.defined_names[name] = DefinedName(name, attr_text=reference)


# the sheet "Schulungen" and its dropdown, only for clubs that have entered trainings in their settings
def repair_trainings(book):
    if not read_settings(book)[0].trainings:
        return
    if schema.TRAININGS_SHEET not in book.sheetnames:
        shown = book.active   # the sheet that opens first stays the same, although the others move
        write_trainings_sheet(book.create_sheet(schema.TRAININGS_SHEET, book.sheetnames.index(schema.FUNCTIONS_SHEET) + 1))
        book.active = shown
    rows = sheet_rows(book[schema.SETTINGS_SHEET], SETTINGS_COLUMNS)
    column = heading_columns(rows[0])[normalize(schema.TRAINING_TYPE_HEADINGS[0])]
    add_list_name(book, schema.TRAININGS_SHEET, get_column_letter(column))


# the columns the club uses (optional ones as in its settings) and their checks
def repair_columns(book, member_sheet):
    for column in read_settings(book)[0].columns():
        if column.field not in member_sheet.columns:
            member_sheet.add_column(column)
    renew_member_checks(member_sheet)


# the checks of the standard columns are written again where the columns are now (they may have been moved);
# checks of other columns are kept. The rows reach well below the last member
def renew_member_checks(member_sheet):
    sheet = member_sheet.sheet
    ours = set(member_sheet.columns.values())
    sheet.data_validations.dataValidation = [
        check for check in sheet.data_validations.dataValidation
        if not any(ours & set(range(area.min_col, area.max_col + 1)) for area in check.sqref.ranges)]
    last_row = max(ROWS, member_sheet.last_row() + ROWS // 2) + 1
    for column in schema.MEMBER_COLUMNS:
        if column.field in member_sheet.columns:
            add_check(sheet, check_for(column.kind), get_column_letter(member_sheet.columns[column.field]), last_row)

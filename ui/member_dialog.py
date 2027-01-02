import datetime

import pandas as pd
from PySide6.QtCore import QDate, QEvent
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDateEdit, QDialog, QDialogButtonBox, QFormLayout,
                               QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QTableWidget,
                               QCheckBox, QTabWidget, QToolButton, QVBoxLayout, QWidget)

from model import schema
from model.functions import Function, function_key
from model.trainings import valid_until
from ui.files_panel import FilesPanel
from ui.theme import muted

EMPTY_DATE = QDate(1800, 1, 1)
COLUMNS = {column.field: column for column in schema.MEMBER_COLUMNS}
ATTRIBUTES = {"phone": "phone_number"}   # field -> attribute of Member, where they differ
GROUPS = [("Mitglied", ["last_name", "first_name", "gender", "birthday", "member_since", "status", "exit_date",
                        "exit_reason", "department", "fee_class", "honorary", "supporting"]),
          ("Kontakt und Bank", ["street", "plz", "ort", "phone", "mobile_phone", "email", "iban", "reference", "note"]),
          ("Dienstzeit", ["birthplace", "old_nr", "service_period", "service_unit", "service_rank",
                          "war_service", "deployments", "decorations"])]
LONG_TEXTS = ("note", "war_service", "deployments", "decorations")
EXIT_REASONS = ["Kündigung", "Umzug", "Verstorben", "Ausschluss"]


def to_date(value):
    return None if value is None or pd.isna(value) else pd.Timestamp(value).date()


# a date that may stay empty: the calendar opens at today, "✕" empties it again
class DateField(QWidget):

    def __init__(self, value=None):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.edit = QDateEdit()
        self.edit.setCalendarPopup(True)
        self.edit.setDisplayFormat("dd.MM.yyyy")
        self.edit.setMinimumDate(EMPTY_DATE)
        self.edit.setMaximumDate(QDate(2100, 12, 31))
        self.edit.setSpecialValueText(" ")   # shown for the minimum date, which means "empty"
        self.edit.calendarWidget().installEventFilter(self)
        clear = QToolButton()
        clear.setText("✕")
        clear.setToolTip("Datum leeren")
        clear.clicked.connect(lambda: self.set_value(None))
        layout.addWidget(self.edit, stretch=1)
        layout.addWidget(clear)
        self.set_value(value)

    def set_value(self, value):
        date = to_date(value)
        self.edit.setDate(EMPTY_DATE if date is None else QDate(date.year, date.month, date.day))

    def value(self):
        date = self.edit.date()
        return None if date == EMPTY_DATE else datetime.date(date.year(), date.month(), date.day())

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.Show and self.value() is None:
            today = QDate.currentDate()
            watched.setCurrentPage(today.year(), today.month())
        return False


def choice_box(values, current, editable=False):
    box = QComboBox()
    box.setEditable(editable)
    box.addItems(list(values) + ([current] if current and current not in values else []))
    box.setCurrentText(current)
    return box


def widget_value(widget):
    if isinstance(widget, DateField):
        return widget.value()
    if isinstance(widget, QComboBox):
        return widget.currentText().strip()
    if isinstance(widget, QCheckBox):
        return "ja" if widget.isChecked() else ""
    if isinstance(widget, QPlainTextEdit):
        return widget.toPlainText().strip()
    return widget.text().strip()


# the functions or the trainings (title = name of their sheet) of a member: what, two dates and a note per row.
# end_of(name, start) gives the second date that belongs to the entry; it is filled in until somebody changes it
class EntryTable(QWidget):

    def __init__(self, title, hint, names, entries, end_of=None):
        super().__init__()
        self.title = title
        self.names = names
        self.end_of = end_of
        self.headings = schema.ENTRY_HEADINGS[title][2:]
        layout = QVBoxLayout(self)
        layout.addWidget(muted(hint))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(self.headings)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        for column, width in enumerate((215, 150, 150)):
            self.table.setColumnWidth(column, width)
        layout.addWidget(self.table, stretch=1)
        for entry in entries:
            self.add_row(entry.function, entry.start, entry.end, entry.note)
        row = QHBoxLayout()
        add_button = QPushButton(self.headings[0] + " hinzufügen")
        add_button.clicked.connect(lambda: self.add_row("", None, None, ""))
        remove_button = QPushButton("Markierte " + self.headings[0] + " entfernen")
        remove_button.clicked.connect(self.remove_rows)
        row.addWidget(add_button)
        row.addWidget(remove_button)
        row.addStretch()
        layout.addLayout(row)
        self.initial = self.keys()

    def add_row(self, name, start, end, note):
        row = self.table.rowCount()
        self.table.insertRow(row)
        # a training has to be one of the settings: only then its period and office are known
        name_box = choice_box([""] + list(self.names), name, editable=self.end_of is None)
        start_field, end_field = DateField(start), DateField(end)
        note_edit = QLineEdit(note)
        note_edit.setCursorPosition(0)   # a long note shows its beginning
        for column, widget in enumerate((name_box, start_field, end_field, note_edit)):
            self.table.setCellWidget(row, column, widget)
        self.table.resizeRowsToContents()
        if self.end_of is not None:
            self.fill_end(name_box, start_field, end_field)

    def fill_end(self, name_box, start_field, end_field):
        proposed = [self.end_of(name_box.currentText(), start_field.value())]

        def update():
            date = self.end_of(name_box.currentText(), start_field.value())
            if end_field.value() in (None, proposed[0]):
                end_field.set_value(date)
            proposed[0] = date
        name_box.currentTextChanged.connect(update)
        start_field.edit.dateChanged.connect(update)

    def remove_rows(self):
        for row in sorted({index.row() for index in self.table.selectedIndexes()}, reverse=True):
            self.table.removeRow(row)

    # [(name, first date, second date, note)] as entered
    def entries(self):
        return [tuple(widget_value(self.table.cellWidget(row, column)) for column in range(4))
                for row in range(self.table.rowCount())]

    def keys(self):
        return [function_key(Function(None, None, "", *entry)) for entry in self.entries()]

    def changed(self):
        return self.keys() != self.initial

    # why this cannot be saved, or None
    def problem(self):
        what, first, second, _ = self.headings
        for name, start, end, _ in self.entries():
            if not name:
                return "Bei einer " + what + " fehlt die Bezeichnung."
            if start and end and end < start:
                return "Bei „" + name + "“ liegt „" + second + "“ vor „" + first + "“."
            if self.end_of is not None and self.changed():
                if not start:
                    return "Bei „" + name + "“ fehlt „" + first + "“."
                if start > datetime.date.today():
                    return "„" + name + "“ liegt in der Zukunft. Bitte erst eintragen, wenn die Schulung gemacht ist."
        return None


# a member to add (member None) or to change. After accept: values() / changed_values(), functions and trainings
# (EntryTable, trainings is None if the club does not use them).
# Optional fields appear if the club uses them; with list_path (the member file) the files of the member as well
class MemberDialog(QDialog):

    def __init__(self, settings, member=None, functions=(), parent=None, list_path=None, trainings=()):
        super().__init__(parent)
        self.member = member
        self.settings = settings
        self.setWindowTitle("Neues Mitglied" if member is None else
                            "Mitglied " + str(member.nr) + ": " + member.full_name())
        self.setMinimumSize(740, 620)
        self.widgets = {}
        used = {column.field for column in settings.columns()}
        self.groups = [(title, [field for field in fields if field in used]) for title, fields in GROUPS]
        self.groups = [(title, fields) for title, fields in self.groups if fields]

        layout = QVBoxLayout(self)
        layout.addWidget(muted("Felder mit * sind Pflicht. Gespeichert wird direkt in der Mitgliederliste; "
                               "Änderungen, die jemand anderes inzwischen gemacht hat, bleiben erhalten."))
        self.tabs = QTabWidget()
        for title, fields in self.groups:
            page = QWidget()
            form = QFormLayout(page)
            if title == "Mitglied" and member is not None:
                form.addRow("Nr:", QLabel(str(member.nr)))
            for field in fields:
                column = COLUMNS[field]
                widget = self.make_widget(column, self.current(field))
                self.widgets[field] = widget
                form.addRow(column.heading + (" *" if column.mandatory else "") + ":", widget)
            self.tabs.addTab(page, title)
        self.functions = EntryTable(schema.FUNCTIONS_SHEET, "Ämter und Aufgaben im Verein (Blatt „Funktionen“). „bis“ leer "
                                    "= bis heute.", settings.lists["Funktionen"], functions)
        self.tabs.addTab(self.functions, schema.FUNCTIONS_SHEET)
        self.trainings = None
        if settings.trainings or trainings:
            self.trainings = EntryTable(schema.TRAININGS_SHEET, "Gemachte Schulungen (Blatt „Schulungen“). Eine Wiederholung "
                                        "als neue Zeile eintragen. „gültig bis“ rechnet die App aus; steht auf dem "
                                        "Zeugnis ein anderes Datum, bitte ändern.",
                                        [kind.name for kind in settings.trainings], trainings, self.training_end)
            self.tabs.addTab(self.trainings, schema.TRAININGS_SHEET)
        self.files = None
        if member is not None and list_path is not None:
            self.files = FilesPanel(list_path, member, self.update_files_title)
            self.tabs.addTab(self.files, "")
            self.update_files_title()
        layout.addWidget(self.tabs, stretch=1)

        self.error_label = QLabel()
        self.error_label.setStyleSheet("color: #dc2626;")
        self.error_label.setWordWrap(True)
        layout.addWidget(self.error_label)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Speichern")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.initial = self.values()

    def update_files_title(self):
        if self.files is not None:
            count = self.files.count()
            self.tabs.setTabText(self.tabs.indexOf(self.files), "Anträge" + (" (" + str(count) + ")" if count else ""))

    def current(self, field):
        if self.member is None:
            return schema.ACTIVE if field == "status" else None
        value = getattr(self.member, ATTRIBUTES.get(field, field))
        return to_date(value) if COLUMNS[field].kind == "date" else value

    def make_widget(self, column, value):
        if column.kind == "date":
            return DateField(value)
        if column.kind == "gender":
            return choice_box([""] + schema.GENDERS, value or "")
        if column.kind == "status":
            return choice_box(schema.STATUSES, value or schema.ACTIVE)
        if column.kind.startswith("list:"):
            return choice_box([""] + self.settings.lists[column.kind.split(":", 1)[1]], value or "", editable=True)
        if column.kind == "yes":
            check = QCheckBox("ja")
            check.setChecked(bool(value))
            return check
        if column.field in LONG_TEXTS:
            edit = QPlainTextEdit(value or "")
            edit.setFixedHeight(80)
            edit.setTabChangesFocus(True)
            return edit
        return QLineEdit(value or "")

    # last day of a training that was done on this day, as the settings of the club say
    def training_end(self, name, done):
        return to_date(valid_until(pd.Timestamp(done) if done else pd.NaT, pd.NaT, self.settings.training_type(name)))

    def show_tab(self, title):
        for index in range(self.tabs.count()):
            if self.tabs.tabText(index) == title:
                self.tabs.setCurrentIndex(index)

    def values(self):
        return {field: widget_value(widget) for field, widget in self.widgets.items()}

    # only what was changed here is saved: a value the dialog cannot show (e.g. an unreadable date) stays
    def changed_values(self):
        return {field: value for field, value in self.values().items() if value != self.initial[field]}

    # --- checks before saving ---------------------------------------------------------------------------------

    # (message, field or table it is about) or (None, None)
    def problems(self):
        values, changed = self.values(), self.changed_values()
        for field, column in COLUMNS.items():
            if column.mandatory and field in values and not values[field]:
                if self.member is None or field in changed:
                    return column.heading + " fehlt.", field
        if values["status"] == schema.LEFT and not values["exit_date"] and (
                self.member is None or {"status", "exit_date"} & set(changed)):
            return "Bei „ausgetreten“ bitte das Datum des Austritts angeben.", "exit_date"
        if values["status"] != schema.LEFT and values["exit_date"] and \
                values["exit_date"] <= datetime.date.today() and {"status", "exit_date"} & set(changed):
            return "Das Austrittsdatum liegt nicht in der Zukunft: bitte Status „ausgetreten“ wählen.", "status"
        birthday, since = values["birthday"], values["member_since"]
        if birthday and birthday > datetime.date.today():
            return "Der Geburtstag liegt in der Zukunft.", "birthday"
        if birthday and since and since < birthday:
            return "Der Eintritt liegt vor dem Geburtstag.", "member_since"
        for table in (self.functions, self.trainings):
            message = table.problem() if table is not None else None
            if message:
                return message, table
        return None, None

    def accept(self):
        message, field = self.problems()
        if message:
            self.error_label.setText(message)
            if isinstance(field, EntryTable):
                self.tabs.setCurrentWidget(field)
            else:
                self.tabs.setCurrentIndex(next(i for i, (_, fields) in enumerate(self.groups) if field in fields))
                self.widgets[field].setFocus()
            return
        super().accept()


# the exit of a member: date and reason; the member stays in the list with status "ausgetreten"
class ExitDialog(QDialog):

    def __init__(self, member, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Austritt erfassen")
        layout = QVBoxLayout(self)
        text = QLabel(member.full_name() + " tritt aus. Die Person bleibt in der Liste (Status „ausgetreten“) und "
                      "zählt nicht mehr für Geburtstage, Ehrungen und Statistik.")
        text.setWordWrap(True)
        layout.addWidget(text)
        self.setMinimumWidth(480)
        form = QFormLayout()
        self.date_field = DateField(datetime.date.today())
        self.reason_box = choice_box([""] + EXIT_REASONS, "", editable=True)
        form.addRow("Austritt am *:", self.date_field)
        form.addRow("Grund:", self.reason_box)
        layout.addLayout(form)
        self.error_label = QLabel()
        self.error_label.setStyleSheet("color: #dc2626;")
        layout.addWidget(self.error_label)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Austritt speichern")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self):
        return {"status": schema.LEFT, "exit_date": self.date_field.value(),
                "exit_reason": self.reason_box.currentText().strip()}

    def accept(self):
        if self.date_field.value() is None:
            self.error_label.setText("Bitte das Datum des Austritts angeben.")
            return
        super().accept()

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QLabel, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from logic.trainings import MISSING, REMINDED, SOON, STATES, URGENT, training_status
from ui.members_page import SortItem, date_item
from ui.theme import heading, muted


# the trainings of all current members, the most urgent first; they are entered in the dialog of the member
class TrainingsPage(QWidget):
    COLUMNS = ["Status", "Name", "Schulung", "Amt", "absolviert am", "gültig bis"]
    edit_requested = Signal(object)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 24, 30, 24)
        layout.setSpacing(12)
        layout.addWidget(heading("Schulungen"))
        layout.addWidget(muted("Doppelklick auf eine Zeile, um beim Mitglied eine Schulung einzutragen. Welche Schulungen es "
                               "gibt und wie oft sie wiederholt werden, steht unter „Einstellungen“."))
        self.count_label = QLabel()
        layout.addWidget(self.count_label)
        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSortIndicator(0, Qt.SortOrder.AscendingOrder)   # by urgency, until clicked
        self.table.cellDoubleClicked.connect(
            lambda row, column: self.edit_requested.emit(self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)))
        layout.addWidget(self.table, stretch=1)

    def set_members(self, members):
        rows = training_status(members)
        reminded = sum(1 for row in rows if row.state in REMINDED)
        self.count_label.setText((str(len(rows)) + (" Eintrag" if len(rows) == 1 else " Einträge") + ", davon " +
                                  str(reminded) + " zu erledigen") if rows else
                                 "Noch keine Schulungen eingetragen.")
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(rows))
        for number, row in enumerate(rows):
            until = date_item(row.until)
            if row.state != MISSING and not until.text():
                until.setText("unbegrenzt")
            items = [SortItem(row.state, (STATES.index(row.state), number)), QTableWidgetItem(row.member.full_name()),
                     QTableWidgetItem(row.training), QTableWidgetItem(row.office), date_item(row.done), until]
            if row.state in URGENT or row.state == SOON:
                items[0].setForeground(QColor("#dc2626" if row.state in URGENT else "#b45309"))
            items[0].setData(Qt.ItemDataRole.UserRole, row.member)
            for column, item in enumerate(items):
                self.table.setItem(number, column, item)
        self.table.setSortingEnabled(True)

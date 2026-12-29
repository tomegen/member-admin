import os

from PySide6.QtCore import QFile, QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QImageReader, QPixmap
from PySide6.QtWidgets import (QFileDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMessageBox,
                               QPushButton, QVBoxLayout, QWidget)

from store.files import add_files, member_files, member_folders
from ui.theme import muted

PREVIEW = QSize(380, 420)
NO_PREVIEW = "Keine Vorschau für diese Datei.\nMit „Öffnen“ ansehen."


# a small picture of an image file, or None; large scans are scaled while reading
def preview(path, size=PREVIEW):
    reader = QImageReader(path)
    reader.setAutoTransform(True)
    full = reader.size()
    if full.isValid() and (full.width() > size.width() or full.height() > size.height()):
        reader.setScaledSize(full.scaled(size, Qt.AspectRatioMode.KeepAspectRatio))
    image = reader.read()
    return None if image.isNull() else QPixmap.fromImage(image)


# applications and certificates of a member (store.files). Files are copied and removed at once, independent of
# "Speichern" in the dialog
class FilesPanel(QWidget):

    def __init__(self, list_path, member, on_change=lambda: None):
        super().__init__()
        self.list_path, self.member, self.on_change = list_path, member, on_change
        self.setAcceptDrops(True)
        layout = QVBoxLayout(self)
        layout.addWidget(muted("Mitgliedsantrag, Urkunden und andere Dateien. Sie liegen im Ordner „Anträge“ neben der "
                               "Mitgliederliste. Dateien hier hineinziehen oder hinzufügen; das wirkt sofort."))
        row = QHBoxLayout()
        self.list = QListWidget()
        self.list.setMinimumWidth(200)
        self.list.currentItemChanged.connect(lambda *_: self.show_preview())
        self.list.itemDoubleClicked.connect(lambda _: self.open_file())
        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture.setMinimumSize(PREVIEW)
        row.addWidget(self.list, stretch=1)
        row.addWidget(self.picture)
        layout.addLayout(row, stretch=1)
        buttons = QHBoxLayout()
        self.add_button, self.open_button = QPushButton("Datei hinzufügen …"), QPushButton("Öffnen")
        self.remove_button, self.folder_button = QPushButton("Entfernen …"), QPushButton("Ordner zeigen")
        for button, action in ((self.add_button, self.choose), (self.open_button, self.open_file),
                               (self.remove_button, self.remove), (self.folder_button, self.open_folder)):
            button.setAutoDefault(False)
            button.clicked.connect(lambda _=False, action=action: action())
            buttons.addWidget(button)
        buttons.addStretch()
        layout.addLayout(buttons)
        self.refresh()

    def count(self):
        return self.list.count()

    def refresh(self, select=None):
        self.list.clear()
        for path in member_files(self.list_path, self.member.nr):
            item = QListWidgetItem(os.path.basename(path))
            item.setData(Qt.ItemDataRole.UserRole, path)
            item.setToolTip(path)
            self.list.addItem(item)
            if path == select:
                self.list.setCurrentItem(item)
        if self.list.currentItem() is None and self.list.count():
            self.list.setCurrentRow(0)
        self.show_preview()
        self.on_change()

    def current(self):
        item = self.list.currentItem()
        return None if item is None else item.data(Qt.ItemDataRole.UserRole)

    def show_preview(self):
        path = self.current()
        pixmap = preview(path) if path else None
        self.picture.setPixmap(pixmap or QPixmap())
        if pixmap is None:
            self.picture.setText(NO_PREVIEW if path else "Noch keine Dateien.")
        self.open_button.setEnabled(path is not None)
        self.remove_button.setEnabled(path is not None)
        self.folder_button.setEnabled(bool(member_folders(self.list_path, self.member.nr)))

    # --- actions (dialogs and system calls are own methods, so tests can replace them) --------------------------

    def show_error(self, text):
        QMessageBox.critical(self, "Dateien", text)

    def ask(self, text):
        return QMessageBox.question(self, "Datei entfernen", text) == QMessageBox.StandardButton.Yes

    def show_in_system(self, path):
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def move_to_trash(self, path):
        return QFile.moveToTrash(path)

    def choose(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Dateien hinzufügen")
        self.add(paths)

    def add(self, paths):
        if not paths:
            return
        added = []
        try:
            added = add_files(self.list_path, self.member, paths)
        except OSError as error:
            self.show_error("Die Datei konnte nicht kopiert werden: " + str(error))
        self.refresh(added[-1] if added else None)

    def open_file(self):
        if self.current():
            self.show_in_system(self.current())

    def open_folder(self):
        for folder in member_folders(self.list_path, self.member.nr)[:1]:
            self.show_in_system(folder)

    def remove(self):
        path = self.current()
        if path and self.ask("„" + os.path.basename(path) + "“ wird für alle, die den Ordner nutzen, entfernt und in "
                             "den Papierkorb dieses Computers gelegt.\n\nEntfernen?"):
            if not self.move_to_trash(path):
                self.show_error("Die Datei konnte nicht in den Papierkorb gelegt werden. Bitte über „Ordner zeigen“ "
                                "von Hand entfernen.")
            self.refresh()

    @staticmethod
    def dropped(event):
        paths = [url.toLocalFile() for url in event.mimeData().urls()]
        return [path for path in paths if os.path.isfile(path)]

    def dragEnterEvent(self, event):
        if self.dropped(event):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.add(self.dropped(event))
        event.acceptProposedAction()

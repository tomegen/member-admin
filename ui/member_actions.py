import datetime
import getpass
import os

from PySide6.QtCore import QFile, QSettings, QStandardPaths
from PySide6.QtWidgets import QFileDialog

from importer.mapping import given_fields
from importer.reader import SourceError
from logic.merge import CHANGED, NEW, SIMILAR, compare, member_values
from model import schema
from model.functions import function_key
from model.members import MemberListError, Members
from store.changes import (add_member, assign_numbers, combine, delete_members, merge_members, update_functions,
                           update_member)
from store.conflict_copies import conflict_copies, move_to_backups
from store.errors import Conflict, Duplicate
from store.files import member_folders
from ui.conflict_dialog import ConflictDialog
from ui.delete_dialog import DeleteDialog
from ui.import_wizard import ImportWizard
from ui.member_dialog import ExitDialog, MemberDialog
from ui.merge_dialog import MergeDialog


# adding, changing and the exit of members: dialog, then MainWindow.save_change (reads the file again afterwards)
class MemberActions:

    def __init__(self, window):
        self.window = window

    @property
    def members(self):
        return self.window.members

    def new_member(self):
        dialog = MemberDialog(self.members.settings, parent=self.window)
        if not dialog.exec():
            return False
        values, functions = dialog.values(), dialog.functions.entries()
        trainings = dialog.trainings.entries() if dialog.trainings is not None else ()

        def retry(error):
            if isinstance(error, Duplicate) and self.window.ask(
                    "Mögliche Dublette", str(error) + "\n\nTrotzdem als neues Mitglied anlegen?"):
                return add_member(values, allow_duplicate=True, functions=functions, trainings=trainings)
            return None
        return self.window.save_change(add_member(values, functions=functions, trainings=trainings), retry)

    # tab: title of the tab of the dialog that is shown first
    def edit_member(self, member, tab=None):
        base = self.base_of(member)
        if base is None:
            return False
        functions, trainings = self.members.functions_of(member.nr), self.members.trainings_of(member.nr)
        dialog = MemberDialog(self.members.settings, member, functions, self.window, list_path=self.window.filename,
                              trainings=trainings)
        if tab is not None:
            dialog.show_tab(tab)
        if not dialog.exec():
            return False
        values = dialog.changed_values()
        # changed functions and trainings: (sheet, as read, as wanted)
        tables = [(title, [function_key(entry) for entry in base_entries], table.entries())
                  for title, base_entries, table in ((schema.FUNCTIONS_SHEET, functions, dialog.functions),
                                                     (schema.TRAININGS_SHEET, trainings, dialog.trainings))
                  if table is not None and table.changed()]
        if not values and not tables:
            return False

        def change(row_base, row_values):
            parts = [update_member(member.nr, row_base, row_values)]
            parts += [update_functions(member.nr, base_keys, entries, title) for title, base_keys, entries in tables]
            return combine(*parts)
        return self.window.save_change(change(base, values), lambda error: self.resolve(error, member, values, change))

    def record_exit(self, member):
        base = self.base_of(member)
        if base is None:
            return False
        dialog = ExitDialog(member, self.window)
        if not dialog.exec():
            return False
        values = dialog.values()

        def change(row_base, row_values):
            return update_member(member.nr, row_base, row_values, action="Austritt")
        return self.window.save_change(change(base, values), lambda error: self.resolve(error, member, values, change))

    def assign_numbers(self):
        return self.window.save_change(assign_numbers())

    # left members whose deletion period is over: the user ticks who is deleted for good
    def delete_due(self):
        due = self.members.deletion_due()
        if not due:
            return False
        dialog = DeleteDialog(due, "Diese ausgetretenen Mitglieder sind länger als " +
                              str(self.members.settings.delete_after) + " Jahre ausgetreten (Löschfrist des Vereins, "
                              "Blatt „Einstellungen“). Angehakte Einträge werden endgültig gelöscht, ihre Anträge und "
                              "Dateien kommen in den Papierkorb.", self.window)
        if not dialog.exec() or not dialog.chosen():
            return False
        return self.delete_for_good(dialog.chosen())

    # the entries, then the files of these people (the nr of a deleted member is never given again)
    def delete_for_good(self, people):
        if not self.window.save_change(delete_members([(member.nr, member.full_name()) for member in people])):
            return False
        left = [folder for member in people for folder in member_folders(self.window.filename, member.nr)
                if not self.move_to_trash(folder)]
        if left:
            self.window.show_error("Dateien nicht gelöscht", "Die Einträge sind gelöscht, diese Ordner aber nicht. "
                                   "Bitte von Hand löschen:\n\n" + "\n".join(left))
        return True

    def move_to_trash(self, path):
        return QFile.moveToTrash(path)

    # one entry for good, e.g. entered by mistake (leaving is "Austritt erfassen")
    def delete_member(self, member):
        if self.base_of(member) is None:
            return False
        warning = "" if member.status == "ausgetreten" else (
            "\n\nAchtung: " + member.full_name() + " ist kein ausgetretenes Mitglied. Wer austritt, sollte mit "
            "„Austritt erfassen“ in der Liste bleiben (Statistik, Ehrungen). Löschen nur, wenn der Eintrag falsch ist.")
        if not self.window.ask("Endgültig löschen", member.full_name() + " (Nr " + str(member.nr) + ") wird endgültig "
                               "aus der Mitgliederliste gelöscht, mit allen Funktionen und Schulungen; Anträge und "
                               "Dateien kommen in den Papierkorb. Im Änderungsprotokoll bleibt "
                               "nur „Nr " + str(member.nr) + " gelöscht“." + warning + "\n\nWirklich löschen?"):
            return False
        return self.delete_for_good([member])

    # comparing needs a number for everybody in the file
    def numbers_ready(self):
        if not any(member.nr is None for member in self.members.members):
            return True
        if self.window.ask("Keine Mitgliedsnummer", "Einige Mitglieder haben noch keine Mitgliedsnummer (Nr). Für den "
                           "Abgleich braucht jedes Mitglied eine.\n\nJetzt Nummern vergeben?"):
            self.assign_numbers()
        return False

    # a list of another program (e.g. new e-mail addresses, the export of the association) is compared with the
    # open file; the user decides what is taken over
    def merge_list(self, path=None):
        if not self.numbers_ready():
            return False
        if path is None:
            folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
            path, _ = QFileDialog.getOpenFileName(self.window, "Liste zum Abgleichen auswählen", folder,
                                                  "Listen (*.xlsx *.xls *.csv)")
            if not path:
                return False
        if os.path.abspath(path) == os.path.abspath(self.window.filename):
            self.window.show_error("Liste abgleichen", "Das ist die geöffnete Mitgliederliste selbst.")
            return False
        try:
            wizard = ImportWizard(path, self.window.config, QSettings().value("editor_name") or getpass.getuser(),
                                  self.window, merge_target=self.members)
        except SourceError as error:
            self.window.show_error("Liste konnte nicht gelesen werden", str(error))
            return False
        if not wizard.exec():
            return False
        fields = given_fields(wizard.targets)
        incoming = [(row.values, fields - row.estimated) for row in wizard.rows if row.include]
        items, only_in_file = compare(incoming, self.members.members, by_number="nr" in wizard.targets)
        return self.save_merge(items, only_in_file, "Liste abgleichen",
                               "Vergleich der Liste „" + os.path.basename(path) + "“ mit der Mitgliederliste.",
                               offer_leave=True, action="Import")

    def save_merge(self, items, only_in_file, title, intro, offer_leave, action):
        if not any(item.kind in (NEW, SIMILAR, CHANGED) for item in items) and not (offer_leave and only_in_file):
            self.window.inform(title, "Keine Unterschiede: Die Mitgliederliste ist bereits auf diesem Stand.")
            return True
        dialog = MergeDialog(items, only_in_file, title, intro, offer_leave, self.window)
        if not dialog.exec():
            return False
        if not dialog.has_changes():
            return True
        return self.window.save_change(merge_members(items, self.members.snapshot.rows, dialog.leave(),
                                                     datetime.date.today(), action))

    # copies made by the sync service when two people saved at the same time: compare, then move to the backups.
    # ask: first ask whether to compare now (after opening the file)
    def check_conflict_copies(self, ask=False):
        for copy in conflict_copies(self.window.filename, self.members.file_id):
            name = os.path.basename(copy)
            if ask and not self.window.ask("Konfliktkopie gefunden", "Neben der Mitgliederliste liegt eine Kopie, "
                                           "die vermutlich beim gleichzeitigen Speichern entstanden ist:\n" + name +
                                           "\n\nJetzt vergleichen und Unterschiede übernehmen?"):
                return False
            if not self.numbers_ready():
                return False
            try:
                other = Members(copy)
            except MemberListError as error:
                self.window.show_error("Konfliktkopie konnte nicht gelesen werden", str(error))
                return False
            used = {column.field for column in self.members.settings.columns()}
            incoming = []
            for m in other.members:
                values = {field: value for field, value in member_values(m).items() if field in used}
                incoming.append((dict(values, nr=m.nr), set(values)))
            items, _ = compare(incoming, self.members.members, by_number=True)
            if not self.save_merge(items, [], "Konfliktkopie vergleichen",
                                   "Unterschiede zwischen der Kopie „" + name + "“ und der Mitgliederliste. "
                                   "Funktionen, Schulungen und Einstellungen der Kopie werden nicht "
                                   "übernommen.",
                                   offer_leave=False, action="zusammengeführt"):
                return False
            move_to_backups(copy, datetime.datetime.now())
            self.window.statusBar().showMessage("Die Konfliktkopie wurde in den Ordner „Sicherungen“ verschoben.",
                                                10000)
            self.window.update_conflict_copies()
        return True

    # the values of the member when the file was read; a member without (unique) nr has to get one first
    def base_of(self, member):
        if member.nr is None:
            if self.window.ask("Keine Mitgliedsnummer", member.full_name() + " hat noch keine Mitgliedsnummer "
                               "(Nr). Ohne Nummer kann die App das Mitglied nicht sicher wiederfinden.\n\n"
                               "Jetzt allen Mitgliedern ohne Nummer eine vergeben?"):
                self.assign_numbers()
            return None
        base = self.members.snapshot.rows.get(member.nr)
        if base is None:
            self.window.show_error("Mitgliedsnummer doppelt", "Die Mitgliedsnummer " + str(member.nr) + " steht "
                                   "mehrmals in der Liste. Bitte zuerst in Excel korrigieren (siehe Datenprüfung).")
        return base

    # somebody changed the same fields in the meantime: the user decides per field, then it is saved again
    def resolve(self, error, member, values, change):
        if not isinstance(error, Conflict):
            return None
        if error.missing:
            self.window.show_error("Mitglied nicht gefunden", str(error) + " Vielleicht wurde es in Excel gelöscht "
                                   "oder umnummeriert. Bitte „Neu einlesen“ und prüfen.")
            return None
        dialog = ConflictDialog(error, member.full_name(), self.window)
        if not dialog.exec():
            return None
        kept = {field.field for field in error.fields if not dialog.keep_mine(field.field)}
        return change(error.theirs, {field: value for field, value in values.items() if field not in kept})

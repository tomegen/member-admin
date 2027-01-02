# Graph Report - member-admin  (2027-01-02)

## Corpus Check
- 67 files · ~52,259 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 2, .ini 1, .iss 1)

## Summary
- 1076 nodes · 3397 edges · 39 communities (26 shown, 13 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 260 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `030db7c2`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- with
- test_store.py
- birthday_calculation.py
- main_window.py
- test_import.py
- MainWindow
- Member
- Release_Notes.md
- Mitglieder Management Portal
- .claude/CLAUDE.md
- to_text
- ExitDialog
- test_store.py
- reader.py
- release
- steps
- version
- ClubSettings
- build
- strategy
- CheckPage
- .write_rows
- mitgliederverwaltung.py
- ResultPage
- FilesPanel
- MemberActions
- changes.py
- MemberEditingUiTest
- Members
- ImportWizard
- MemberDialog
- TrainingsUiTest
- CheckPage
- EntryTable
- MergeDialog
- read_source
- ImportRow

## God Nodes (most connected - your core abstractions)
1. `save()` - 60 edges
2. `MainWindow` - 47 edges
3. `normalize()` - 44 edges
4. `to_text()` - 44 edges
5. `Members` - 42 edges
6. `muted()` - 37 edges
7. `ClubSettings` - 33 edges
8. `update_member()` - 33 edges
9. `Aufbau` - 33 edges
10. `ClubSettingsDialog` - 29 edges

## Surprising Connections (you probably didn't know these)
- `7. Tests` --references--> `is_standard()`  [INFERRED]
  PLAN_DATA_STORAGE.md → model/club_file.py
- `Aufbau` --references--> `training_status()`  [INFERRED]
  CLAUDE.md → logic/trainings.py
- `6. Code` --references--> `is_standard()`  [INFERRED]
  PLAN_DATA_STORAGE.md → model/club_file.py
- `Aufbau` --references--> `is_standard_file()`  [INFERRED]
  CLAUDE.md → model/club_file.py
- `Aufbau` --references--> `ClubSettings`  [INFERRED]
  CLAUDE.md → model/club_settings.py

## Import Cycles
- None detected.

## Communities (39 total, 13 thin omitted)

### Community 0 - "with"
Cohesion: 0.18
Nodes (11): with, cache, cache-dependency-path, files, if-no-files-found, merge-multiple, name, path (+3 more)

### Community 1 - "test_store.py"
Cohesion: 0.08
Nodes (32): find_inno_setup(), package(), package_mac(), package_windows(), Aufbau, backup_folder(), backups_of(), rotate() (+24 more)

### Community 2 - "birthday_calculation.py"
Cohesion: 0.06
Nodes (35): ConfigError, parse_numbers(), find_birthdays(), is_birthday(), write_birthdays_into_ics(), write_birthdays_into_txt(), reminder(), with_gift() (+27 more)

### Community 3 - "main_window.py"
Cohesion: 0.07
Nodes (26): offices_on(), reminder_text(), state_of(), training_status(), office_for(), is_usable(), training_issues(), valid_until() (+18 more)

### Community 4 - "test_import.py"
Cohesion: 0.20
Nodes (7): assign_numbers(), suggest_columns(), ConvertTest, ImportTest, MappingTest, WriterTest, write()

### Community 5 - "MainWindow"
Cohesion: 0.07
Nodes (9): file_hash(), ImportUiTest, run(), run(), run(), run(), UiTest, MainWindow (+1 more)

### Community 6 - "Member"
Cohesion: 0.05
Nodes (34): Ausgabe, Auswertungen, Bedienung und Betrieb, Daten und Excel (Fehler an der Quelle vermeiden), Ideen für das Mitglieder Management Portal, Kostenloser Download (2026-11-17 umgesetzt, live: tomegen.github.io/member-admin), Meine Reihenfolge, Mitglieder in der App pflegen (nur notiert, nicht umsetzen) (+26 more)

### Community 7 - "Release_Notes.md"
Cohesion: 0.20
Nodes (9): Version 0.0.1, Version 0.0.2, Version 0.0.3, Version 0.1.0, Version 0.2.0, Version 0.2.1, Version 0.3.0, Version 0.5.0 (+1 more)

### Community 8 - "Mitglieder Management Portal"
Cohesion: 0.20
Nodes (9): Die Mitgliederliste (Excel-Datei), Einstellungen, Für Entwickler, Gemeinsam nutzen und Sicherheit, Installation, Liste übernehmen (Import) und abgleichen, Mitglieder Management Portal, Regeln der Berechnung (+1 more)

### Community 10 - "to_text"
Cohesion: 0.18
Nodes (14): estimate_genders(), gender_of_first_name(), convert(), distinct_values(), share(), split_name(), split_plz_ort(), suggest_value() (+6 more)

### Community 11 - "ExitDialog"
Cohesion: 0.15
Nodes (6): ConflictDialog, change(), change(), choice_box(), DateField, ExitDialog

### Community 12 - "test_store.py"
Cohesion: 0.07
Nodes (19): function_key(), update_functions(), update_member(), lock_owner(), owner_in(), save(), AddTest, DeleteTest (+11 more)

### Community 13 - "reader.py"
Cohesion: 0.18
Nodes (13): first_sheet_with_data(), guess_delimiter(), is_empty_row(), pick(), read_csv(), read_xls(), read_xlsx(), Source (+5 more)

### Community 14 - "release"
Cohesion: 0.22
Nodes (9): jobs, release, name, permissions, contents, if, needs, permissions (+1 more)

### Community 15 - "steps"
Cohesion: 0.25
Nodes (9): steps, steps, continue-on-error, if, name, run, shell, timeout-minutes (+1 more)

### Community 16 - "version"
Cohesion: 0.22
Nodes (9): version, on, push, workflow_dispatch, branches, description, required, type (+1 more)

### Community 17 - "ClubSettings"
Cohesion: 0.06
Nodes (14): CLAUDE.md — member-admin ("Mitglieder Management Portal"), Entwickeln (macOS/Windows), graphify, Neuer Chat — so einsteigen, Regeln für Änderungen, Verteilung / offene Punkte (Stand 2026-11-22), Was die App kann, ClubSettings (+6 more)

### Community 18 - "build"
Cohesion: 0.33
Nodes (6): env, runs-on, timeout-minutes, QT_QPA_PLATFORM, build, env

### Community 19 - "strategy"
Cohesion: 0.33
Nodes (6): strategy, name, os, include, fail-fast, matrix

### Community 20 - "CheckPage"
Cohesion: 0.11
Nodes (8): guess_header_row(), known_headings(), ColumnsPage, error_label(), make_table(), SourcePage, TargetPage, ValuesPage

### Community 21 - ".write_rows"
Cohesion: 0.16
Nodes (6): MemberListError, missing_columns_error(), DataCheckTest, MemberListTest, StandardBase, StandardFileTest

### Community 22 - "mitgliederverwaltung.py"
Cohesion: 0.06
Nodes (31): Config, write_statistics_into_xlsx(), add_check(), check_for(), date_check(), list_check(), number_check(), write_entries_sheet() (+23 more)

### Community 26 - "MemberActions"
Cohesion: 0.22
Nodes (3): given_fields(), DeleteDialog, MemberActions

### Community 27 - "changes.py"
Cohesion: 0.06
Nodes (73): Festlegungen (nicht rückgängig machen), write_standard_file(), compare(), FileIndex, key(), member_values(), MergeItem, name_key() (+65 more)

### Community 29 - "Members"
Cohesion: 0.18
Nodes (3): Table, Members, OptionalColumnsTest

### Community 32 - "TrainingsUiTest"
Cohesion: 0.27
Nodes (4): fill(), TrainingsUiTest, run(), renew()

## Knowledge Gaps
- **13 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Members` connect `Members` to `test_store.py`, `birthday_calculation.py`, `test_import.py`, `MainWindow`, `Member`, `test_store.py`, `reader.py`, `ClubSettings`, `.write_rows`, `mitgliederverwaltung.py`, `MemberActions`, `changes.py`?**
  _High betweenness centrality (0.068) - this node is a cross-community bridge._
- **Are the 11 inferred relationships involving `MainWindow` (e.g. with `ImportUiTest` and `StandardFileBase`) actually correct?**
  _`MainWindow` has 11 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_store.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07832167832167833 - nodes in this community are weakly interconnected._
- **Why does `save()` connect `test_store.py` to `test_store.py`, `birthday_calculation.py`, `MainWindow`, `reader.py`, `mitgliederverwaltung.py`, `changes.py`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Should `birthday_calculation.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05792759051186017 - nodes in this community are weakly interconnected._
- **Why does `Aufbau` connect `test_store.py` to `birthday_calculation.py`, `main_window.py`, `MainWindow`, `Member`, `to_text`, `ExitDialog`, `test_store.py`, `reader.py`, `ClubSettings`, `.write_rows`, `mitgliederverwaltung.py`, `changes.py`, `Members`?**
  _High betweenness centrality (0.046) - this node is a cross-community bridge._
- **Should `main_window.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07043167802661474 - nodes in this community are weakly interconnected._
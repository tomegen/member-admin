import re
from collections import namedtuple

from model import schema
from model.club_file import choice, heading_columns, sheet_rows, whole_number
from model.columns import normalize
from model.issue import Issue
from model.values import to_text

SHEET_NAME = "Blatt „Einstellungen“"   # shown in the data check instead of a member name
SETTINGS_COLUMNS = 30                  # A to K, the trainings (M to P) and room for moved or own columns

# one row of the occasions; years None means "keine" (nothing of this kind is celebrated)
Occasion = namedtuple("Occasion", "kind years gift note")
# a training: repeated after years (None = never), reminder months before it expires; offices: who holds one of these
# functions needs it (empty = only the members who have it are reminded)
TrainingType = namedtuple("TrainingType", "name years months offices")
PURPOSES = {"birthdays": schema.PASSIVE_BIRTHDAYS, "honors": schema.PASSIVE_HONORS,
            "statistics": schema.PASSIVE_STATISTICS}
YES_NO = ["ja", "nein"]


# the settings of a club, kept in its member file; what is not in the file has the default
class ClubSettings:

    def __init__(self, occasions=(), lists=None, general=None, trainings=()):
        self.occasions = list(occasions)
        self.trainings = list(trainings)
        self.lists = {name: list((lists or {}).get(name, [])) for name, _ in schema.VALUE_LISTS}
        self.general = {key: parse_general(key, value)[0] for key, value in schema.GENERAL_DEFAULTS}
        self.general.update(general or {})

    # the selectable numbers of a kind (birthday or honor); without any row of this kind the defaults apply
    def numbers(self, kind, defaults):
        rows = [occasion for occasion in self.occasions if occasion.kind == kind]
        if not rows:
            return list(defaults)
        return sorted({occasion.years for occasion in rows if occasion.years is not None})

    def gifts(self, kind):
        return {occasion.years: occasion.gift for occasion in self.occasions
                if occasion.kind == kind and occasion.years is not None and occasion.gift}

    # do passive members count for "birthdays", "honors" or "statistics"
    def passive(self, purpose):
        return self.general[PURPOSES[purpose]]

    # the columns of the member list this club uses (some are optional)
    def columns(self):
        return schema.used_columns(self.general)

    # the training of this name, None if the club does not know it
    def training_type(self, name):
        return next((kind for kind in self.trainings if normalize(kind.name) == normalize(name)), None)

    @property
    def club_name(self):
        return self.general[schema.CLUB_NAME]

    @property
    def delete_after(self):
        return self.general[schema.DELETE_AFTER]

    @property
    def reminder_days(self):
        return self.general[schema.REMINDER_DAYS]

    # the parts that are saved and compared one by one: {label: value that compares}; notes are not compared
    def areas(self):
        found = {"Anlässe": tuple(sorted((o.kind, -1 if o.years is None else o.years, o.gift)
                                         for o in self.occasions))}
        found.update({name: tuple(values) for name, values in self.lists.items()})
        found[schema.TRAININGS_SHEET] = tuple(
            (kind.name, "einmalig" if kind.years is None else "alle " + str(kind.years) + " Jahre",
             "Erinnerung " + str(kind.months) + " Monate vorher", ", ".join(kind.offices)) for kind in self.trainings)
        found.update(self.general)
        return found


# text of a general setting in the file -> (value, problem or None); with a problem the value is not used
def parse_general(key, value):
    text = to_text(value)
    if key == schema.CLUB_NAME:
        return text, None
    if key == schema.DELETE_AFTER:
        if text.casefold() in ("", "nie"):
            return None, None
        number = whole_number(value)
        return (number, None) if number is not None else (None, "„" + text + "“ ist keine Zahl von Jahren oder „nie“")
    if key == schema.REMINDER_DAYS:
        if text in ("", "0"):
            return 0, None
        number = whole_number(value)
        return (number, None) if number is not None else (None, "„" + text + "“ ist keine Zahl von Tagen")
    answer = choice(value, YES_NO)
    if answer:
        return answer == "ja", None
    return True, "„" + text + "“ ist nicht „ja“ oder „nein“"


# value of a general setting -> text in the file
def general_text(key, value):
    if key == schema.DELETE_AFTER:
        return "nie" if value is None else value
    if isinstance(value, bool):
        return "ja" if value else "nein"
    return value


# "1. Kassier, 2. Kassier" -> ("1. Kassier", "2. Kassier")
def split_offices(text):
    return tuple(dict.fromkeys(part.strip() for part in re.split("[,;]", to_text(text)) if part.strip()))


# the offices that are not in the list "Funktionen" of the club: nobody would be found for them
def unknown_offices(offices, functions):
    known = {normalize(function) for function in functions}
    return [office for office in offices if normalize(office) not in known]


# the trainings in the settings sheet; columns: heading -> column, problem(row, message) reports a finding
def read_training_types(rows, columns, functions, problem):
    positions = [columns.get(normalize(heading)) for heading in schema.TRAINING_TYPE_HEADINGS]
    found = []
    if positions[0] is None:
        return found
    for row, values in enumerate(rows[1:], start=2):
        name, years, months, offices = (values[index - 1] if index else None for index in positions)
        name = to_text(name)
        if not name:
            continue
        if any(normalize(kind.name) == normalize(name) for kind in found):
            problem(row, "Schulung „" + name + "“ steht doppelt in der Liste, es gilt die erste Zeile.")
            continue
        interval, reminder = whole_number(years), whole_number(months)
        if interval is None and to_text(years).casefold() not in ("", "0", "nie", "keine", "einmalig"):
            problem(row, "Schulung „" + name + "“: „" + to_text(years) + "“ ist keine Zahl von Jahren, es gibt keine Frist.")
        if reminder is None and to_text(months) == "0":
            reminder = 0
        elif reminder is None:
            reminder = schema.TRAINING_REMINDER
            if to_text(months):
                problem(row, "Schulung „" + name + "“: „" + to_text(months) + "“ ist keine Zahl von Monaten, es gelten " +
                        str(reminder) + " Monate.")
        kind = TrainingType(name, interval, reminder, split_offices(offices))
        for office in unknown_offices(kind.offices, functions):
            problem(row, "Schulung „" + name + "“: Das Amt „" + office + "“ steht nicht in der Liste „Funktionen“.")
        found.append(kind)
    return found


# reads the sheet "Einstellungen": (ClubSettings, [Issue]); a missing sheet means defaults
def read_settings(book):
    if schema.SETTINGS_SHEET not in book.sheetnames:
        return ClubSettings(), []
    rows = sheet_rows(book[schema.SETTINGS_SHEET], SETTINGS_COLUMNS)
    if not rows:
        return ClubSettings(), []
    columns = heading_columns(rows[0])
    issues = []

    def problem(row, message):
        issues.append(Issue(row, SHEET_NAME, True, message))

    def column(heading):
        return columns.get(normalize(heading))

    occasions = []
    kind_column, years_column = column(schema.OCCASION_HEADINGS[0]), column(schema.OCCASION_HEADINGS[1])
    gift_column, note_column = column(schema.OCCASION_HEADINGS[2]), column(schema.OCCASION_HEADINGS[3])
    if kind_column is None or years_column is None:
        problem(1, "Die Überschriften „Anlass“ und „Jahre“ fehlen, es gelten die Standardwerte.")
    else:
        for row, values in enumerate(rows[1:], start=2):
            raw_kind, raw_years = to_text(values[kind_column - 1]), to_text(values[years_column - 1])
            if not raw_kind and not raw_years:
                continue
            kind = choice(raw_kind, [schema.BIRTHDAY, schema.HONOR])
            years = whole_number(values[years_column - 1])
            if not kind:
                problem(row, "Anlass „" + raw_kind + "“ ist weder Geburtstag noch Jubiläum.")
            elif years is None and raw_years.casefold() != "keine":
                problem(row, "„" + raw_years + "“ ist keine Zahl von Jahren (oder „keine“).")
            else:
                occasions.append(Occasion(kind, years,
                                          to_text(values[gift_column - 1]) if gift_column else "",
                                          to_text(values[note_column - 1]) if note_column else ""))

    lists = {}
    for name, _ in schema.VALUE_LISTS:
        index = column(name)
        values = [to_text(values[index - 1]) for values in rows[1:]] if index else []
        lists[name] = list(dict.fromkeys(value for value in values if value))   # without gaps and twins

    general = {}
    key_column, value_column = column(schema.GENERAL_HEADINGS[0]), column(schema.GENERAL_HEADINGS[1])
    if key_column and value_column:
        known = {normalize(key): key for key, _ in schema.GENERAL_DEFAULTS}
        for row, values in enumerate(rows[1:], start=2):
            key = known.get(normalize(to_text(values[key_column - 1])))
            if key is not None:
                value, message = parse_general(key, values[value_column - 1])
                if message:
                    problem(row, key + ": " + message + ", es gilt der Standardwert.")
                else:
                    general[key] = value
    trainings = read_training_types(rows, columns, lists["Funktionen"], problem)
    return ClubSettings(occasions, lists, general, trainings), issues

import pandas as pd

from logic.date_utils import shift_years
from model import schema
from model.issue import Issue

SHEET_NAME = "Blatt „" + schema.TRAININGS_SHEET + "“"   # shown in the data check instead of a member name


# last day a training is valid: the date in the file, else the day it was done plus the years of its kind
# (model.club_settings.TrainingType or None); NaT = for ever, or not known because both dates are missing
def valid_until(done, until, kind):
    if not pd.isna(until) or kind is None or kind.years is None or pd.isna(done):
        return until
    return shift_years(done, kind.years)


# an entry counts if the training is done and it is known how long it is valid
def is_usable(training, kind, today):
    if not pd.isna(training.start) and training.start > today:
        return False
    return kind is None or kind.years is None or not pd.isna(valid_until(training.start, training.end, kind))


# findings of the rows of the sheet "Schulungen" (besides the ones of model.functions.read_functions)
def training_issues(trainings, settings, today):
    issues = []
    for training in trainings:
        if not training.function:
            continue
        kind = settings.training_type(training.function)
        text = (training.name + ": " if training.name else "") + "Schulung „" + training.function + "“ "
        if kind is None:
            issues.append(Issue(training.row, SHEET_NAME, True, text + "steht nicht in den Einstellungen des Vereins, es "
                                                                       "gilt nur ein eingetragenes „gültig bis“."))
        if not pd.isna(training.start) and training.start > today:
            issues.append(Issue(training.row, SHEET_NAME, True, text + "liegt in der Zukunft und zählt noch nicht."))
        elif not is_usable(training, kind, today):
            issues.append(Issue(training.row, SHEET_NAME, True, text + "hat kein Datum und zählt nicht."))
    return issues

from collections import namedtuple

import pandas as pd

from model import schema
from model.columns import normalize
from model.trainings import is_usable, valid_until

# state of a training, the most urgent first
MISSING, EXPIRED, SOON, VALID, NOT_NEEDED = "fehlt", "abgelaufen", "läuft bald ab", "gültig", "nicht nötig (kein Amt)"
STATES = [MISSING, EXPIRED, SOON, VALID, NOT_NEEDED]
URGENT = (MISSING, EXPIRED)
REMINDED = (MISSING, EXPIRED, SOON)

# office: the function that needs the training ("" = none); done and until may be NaT (until NaT = for ever)
TrainingStatus = namedtuple("TrainingStatus", "member training office done until state")


# the functions a member holds on this day, as written in the file
def offices_on(functions, today):
    return [function.function for function in functions
            if (pd.isna(function.start) or function.start <= today) and (pd.isna(function.end) or function.end >= today)]


# the trainings of the current members, the most urgent first: [TrainingStatus]. Of a repeated training only the entry
# that is valid longest counts. Who holds an office that needs a training but has none is listed as well
def training_status(members, today=None):
    today = members.today if today is None else pd.Timestamp(today).normalize()
    settings = members.settings
    found = []
    for member in members.members:
        if not member.is_member or member.nr is None:
            continue
        held = offices_on(members.functions_of(member.nr), today)

        def office_for(kind):
            wanted = {normalize(office) for office in kind.offices}
            return ", ".join(dict.fromkeys(office for office in held if normalize(office) in wanted))

        best = {}   # normalized name -> (until or the end of time, entry, until)
        for training in members.trainings_of(member.nr):
            kind = settings.training_type(training.function)
            if training.function and is_usable(training, kind, today):
                until = valid_until(training.start, training.end, kind)
                rank = pd.Timestamp.max if pd.isna(until) else until
                key = normalize(training.function)
                if key not in best or rank > best[key][0]:
                    best[key] = (rank, training, until)
        for _, training, until in best.values():
            kind = settings.training_type(training.function)
            office = office_for(kind) if kind else ""
            needed = kind is None or not kind.offices or bool(office)
            found.append(TrainingStatus(member, kind.name if kind else training.function, office, training.start, until,
                                        state_of(until, kind, today) if needed else NOT_NEEDED))
        for kind in settings.trainings:
            if normalize(kind.name) not in best and office_for(kind):
                found.append(TrainingStatus(member, kind.name, office_for(kind), pd.NaT, pd.NaT, MISSING))
    return sorted(found, key=lambda row: (STATES.index(row.state), pd.Timestamp.max if pd.isna(row.until) else row.until,
                                          row.member.last_name, row.member.first_name, row.training))


# the last day still counts as valid
def state_of(until, kind, today):
    if pd.isna(until):
        return VALID
    if until < today:
        return EXPIRED
    months = kind.months if kind else schema.TRAINING_REMINDER
    return SOON if until - pd.DateOffset(months=months) <= today else VALID


# one line for the overview, e.g. "Max Muster (Schießwart): Schießwart-Schulung läuft am 12.03.2027 ab"
def reminder_text(row):
    text = row.member.full_name() + (" (" + row.office + ")" if row.office else "") + ": " + row.training + " "
    if row.state == MISSING:
        return text + "fehlt"
    date = row.until.strftime("%d.%m.%Y")
    return text + ("ist am " + date + " abgelaufen" if row.state == EXPIRED else "läuft am " + date + " ab")

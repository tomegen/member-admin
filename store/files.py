import os
import re
import shutil
import unicodedata

# Applications, certificates and other files of a member lie in the folder "Anträge" next to the member file, one
# folder per member: "012 Muster Max". The leading nr identifies the member (it is never given twice), the name is
# only for people. The folder can be used without the app; nothing about the files is stored in the member file.
FOLDER = "Anträge"
IGNORED = ("desktop.ini", "thumbs.db")


def same_text(first, second):   # an "ä" is stored in two ways, depending on the system that created the folder
    return unicodedata.normalize("NFC", first).casefold() == unicodedata.normalize("NFC", second).casefold()


def base_folder(list_path):
    parent = os.path.dirname(os.path.abspath(list_path))
    try:
        for entry in os.listdir(parent):
            if same_text(entry, FOLDER) and os.path.isdir(os.path.join(parent, entry)):
                return os.path.join(parent, entry)
    except OSError:
        pass
    return os.path.join(parent, FOLDER)


# "012 Muster Max" without characters that are not allowed in file names on windows
def folder_name(member):
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', " ", member.last_name + " " + member.first_name)
    return " ".join(("%03d %s" % (member.nr, name)).split()).rstrip(". ")


# the folders of a member; normally one, more if somebody created a second one by hand
def member_folders(list_path, nr):
    base = base_folder(list_path)
    try:
        entries = sorted(os.listdir(base))
    except OSError:
        return []
    found = []
    for entry in entries:
        match = re.match(r"\d+(?!\d)", entry)
        if match and int(match.group()) == nr and os.path.isdir(os.path.join(base, entry)):
            found.append(os.path.join(base, entry))
    return found


def member_files(list_path, nr):
    found = []
    for folder in member_folders(list_path, nr):
        try:
            entries = sorted(os.listdir(folder), key=str.casefold)
        except OSError:
            continue
        found += [os.path.join(folder, entry) for entry in entries
                  if not entry.startswith((".", "~$")) and entry.casefold() not in IGNORED and
                  os.path.isfile(os.path.join(folder, entry))]
    return found


def free_path(folder, name):
    stem, extension = os.path.splitext(name)
    path, counter = os.path.join(folder, name), 2
    while os.path.exists(path):
        path = os.path.join(folder, stem + " (" + str(counter) + ")" + extension)
        counter += 1
    return path


# copies files into the folder of the member (created if needed); the originals stay, nothing is overwritten
def add_files(list_path, member, sources):
    folders = member_folders(list_path, member.nr)
    folder = folders[0] if folders else os.path.join(base_folder(list_path), folder_name(member))
    os.makedirs(folder, exist_ok=True)
    added = []
    for source in sources:
        target = free_path(folder, os.path.basename(source))
        shutil.copyfile(source, target)
        added.append(target)
    return added

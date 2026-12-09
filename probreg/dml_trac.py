"""dml voor probreg met sql om de Trac database uit te lezen
"""
import os
import datetime as dt
import sqlite3 as sql
from contextlib import closing

DBLOC = os.path.expanduser('~/lemontrac/db/trac.db')
kopdict = {
    "0": ("Lijst", 'index'),
    "1": ("Titel/Status", 'detail'),
    "2": ("Voortgang", 'voortg')
}

statdict = {
    "new": ("new", 0, -1),
    "accepted": ("accepted", 1, -1),
    "closed": ("closed", 2, -1),
    "on hold": ("on hold", 3, -1),
    "postponed": ("postponed", 4, -1),
}

catdict = {
    "defect": ("defect", 0, -1),
    "enhancement": ("enhancement", 1, -1),
    "task": ("task", 2, -1),
}


class DataError(ValueError):
    "gesubclassde exception om rsultaat testen te vereenvoudigen"


def getsql(con, cmd, args=None):
    """retrieval sql uitvoeren en resultaat teruggeven

    resultaat = []: query levert niks op
    """
    if args is None:
        args = ()
    try:
        result = [x for x in con.execute(cmd, args)]
    except (sql.ProgrammingError, sql.OperationalError) as err:
        raise DataError(str(err))
    return result


def get_acties(naam, select=None, arch="", user=None):
    """selecteer acties; geef het resultaat terug of throw an exception

    selectie mogelijk op id (groter dan / kleiner dan), soort, status, (deel van) titel
    een selecteer-key mag een van de volgejde waarden zijn:
    "idlt" - in dat geval moet de waarde een string zijn waarmee vergeleken wordt,
    "idgt" - in dat geval moet de waarde een string zijn waarmee vergeleken wordt,
    "soort" - in dat geval moet de waarde een list zijn van mogelijke soorten,
    "status" - in dat geval moet de waarde een list zijn van mogelijke statussen,
    "titel" - in dat geval moet de waarde een string zijn die in de titel moet voorkomen
    eventueel wildcards:
        als de string niet begint met een * dan moet de titel ermee beginnen
        als de string niet eindigt met een * dan moet de titel ermee eindigen
        als er een * in zit moet wat ervoor zit en erna komt in de titel zitten
    de argumenten `naam`, `arch` en  `user` worden niet gebruikt maar zijn voor compatibiliteit
    met de andere dml versie
    aan de elementen van het resultaat worden twee dummy subelementen toegevoegd
    om in de aanroepende routine het trac backend te kunnen identificeren
    """
    if select is None:
        select = {}
        # if not arch:
        #     return
    if "id" in select:
        if "idlt" not in select and "idgt" not in select:
            raise DataError("Foutieve combinatie van selectie-argumenten opgegeven")
    sel = [""]
    args = []
    item_lt = select.pop("idlt", "")
    enof = select.pop("id", "")
    item_gt = select.pop("idgt", "")
    if item_gt:
        sel[0] += "id > ?"
        if item_lt:
            sel[0] = f"({sel[0]} {enof} "
        args.append(item_gt)
    if item_lt:
        sel[0] += "id < ?"
        args.append(item_lt)
        if item_gt:
            sel[0] += ")"
    if sel == [""]:
        sel = []
    item = select.pop("soort", "")
    if item:
        if len(item) == 1:
            sel.append("type = ?")
            args.append(item[0])
        else:
            append_to_sel = "type in ("
            for value in item[:-1]:
                append_to_sel += "?,"
                args.append(value)
            sel.append(append_to_sel + '?)')
            args.append(item[-1])
    item = select.pop("status", "")
    if item:
        if len(item) == 1:
            sel.append("status = ?")
            args.append(item[0])
        else:
            append_to_sel = "status in ("
            for value in item[:-1]:
                append_to_sel += "?,"
                args.append(value)
            sel.append(append_to_sel + '?)')
            args.append(item[-1])
    item = select.pop("titel", "")
    if item:
        # {'titel': [('about', 'scripts'), ('title', 'script'), ('and',)]}
        ask = ''
        if item.get('about', ''):
            ask += 'component like ?'
            if item.get('title', ''):
                ask = f'({ask} and ' if item['and'] else f'({ask} or '
            args.append(f"%{item['about']}%")
        if item.get('title', ''):
            ask += "summary like ?"
            if item.get('about', ''):
                ask += ')'
            args.append(f"%{item['title']}%")
        sel.append(ask)
    if select:
        raise DataError("Foutief selectie-argument opgegeven")
    con = sql.connect(DBLOC)
    cmd = "select id, time, type, status, changetime, component, summary from ticket"
    if sel:
        cmd += f" where {' and '.join(sel)}"
    data = getsql(con, cmd, args)
    result = []
    for item in data:
        new_item = [f'{item[0]:4}',
                    dt.datetime.fromtimestamp(item[1] / 1000000).strftime('%d-%m-%Y %H:%M:%S'),
                    item[2], item[3],
                    dt.datetime.fromtimestamp(item[4] / 1000000).strftime('%d-%m-%Y %H:%M:%S'),
                    item[5], item[6], '', '']
        result.append(new_item)
    return result


class Settings:
    """instellingen voor project

    buffer tussen programma en database
    self.kop is een dict met volgnummer als key en titel en link als waarde
    self.stat is een dict met code als key en titel, volgorde en record-id
        als waarde
    self.cat idem
    de get methoden zijn voor het gemak
    wijzigen doe je maar direct in de attributen (properties van maken?)
    """
    def __init__(self, fnaam=""):
        self.kop = kopdict
        self.stat = statdict
        self.cat = catdict
        self.imagecount = 0   # compatibility with dml_xml.py
        self.startitem = ''   # compatibility with dml_xml.py
        self.meld = ''
        self.naam = fnaam


class Actie:
    """lijst alle gegevens van een bepaald item"""
    def __init__(self, naam, id_, user=None):
        # user is alleen voor API compatibilty
        self.meld = ''
        self.naam = naam
        self.settings = Settings(naam)
        self.id = id_
        self.over = self.titel = self.gewijzigd = ''
        self.status, self.soort, self.arch = 1, 1, False
        self.melding = ''
        self.exists = False
        self.imagelist = []                     # compatibility
        self.con = sql.connect(DBLOC)
        self.con.row_factory = sql.Row
        if self.id in (0, "0"):
            raise DataError('Illegal operation: create new action')
        else:
            self.read()

    def read(self):
        "gegevens lezen van een bepaalde actie"
        data = getsql(self.con, "select id, type, time, changetime, status, resolution,"
                      " summary, description, component from ticket where id = ?", (self.id,))
        if len(data) == 0:
            self.exists = False
            return
        for item in data:
            self.id = f'{item[0]:4}'
            self.soort = item[1]
            self.datum = dt.datetime.fromtimestamp(item[2] / 1000000).strftime('%d-%m-%Y %H:%M:%S')
            self.updated = dt.datetime.fromtimestamp(item[3] / 1000000).strftime('%d-%m-%Y %H:%M:%S')
            self.status, self.result, self.titel, self.melding, self.over = item[4:]
        data = getsql(self.con, "select time, field, oldvalue, newvalue from ticket_change"
                      " where ticket = ?", (self.id,))
        self.events = []
        for time, field, oldvalue, newvalue in data:
            date = dt.datetime.fromtimestamp(time / 1000000).strftime('%d-%m-%Y %H:%M:%S')
            text = ''
            if field == 'comment':
                seqno = oldvalue
                text = newvalue
            elif field == 'component':
                if oldvalue and oldvalue != '(unassigned)':
                    text = f'gewijzigd van "{oldvalue}" in'
                else:
                    text = 'ingesteld op'
                text = f'component (project) {text} "{newvalue}"'
            elif field == 'description':
                text = f'description {"gewijzigd" if oldvalue else "opgegeven"}'
            elif field == 'resolution':
                if oldvalue and not newvalue:
                    text = f'oplossing ("{oldvalue}") verwijderd'
                elif newvalue and not oldvalue:
                    text = f'oplossing ingesteld op "{newvalue}"'
                else:
                    text = f'oplossing gewijzigd van "{oldvalue}" in "{newvalue}"'
            elif field in ('status', 'type'):
                text = f'{field} gewijzigd van "{oldvalue}" in "{newvalue}"'
            elif field == 'summary':
                text = f'summary {'gewijzigd' if oldvalue else 'opgegeven'}'
            if text:
                self.events.append((date, text))
        self.exists = True

    def cleanup(self):                           # compatibility with dml_xml.py
        "images opruimen"

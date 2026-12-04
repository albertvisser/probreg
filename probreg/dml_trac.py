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
    "0": ("new", 0, -1),
    "1": ("accepted", 1, -1),
    "2": ("closed", 2, -1),
    "3": ("on hold", 3, -1),
    "4": ("postponed", 4, -1),
}

catdict = {
    "D": ("defect", 0, -1),
    "E": ("enhancement", 1, -1),
    "T": ("task", 2, -1),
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
            sel[0] = "({} {} ".format(sel[0], enof)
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
        sel.append("summary like ?")
        args.append(f"%{item}%")
    if select:
        raise DataError("Foutief selectie-argument opgegeven")
    # if arch == "":
    #     sel.append("arch = 0")
    # elif arch == "arch":
    #     sel.append("arch = 1")
    # elif arch != "alles":
    #     raise DataError("Foutieve waarde voor archief opgegeven "
    #                     "(moet niks, 'arch'  of 'alles' zijn)")
    con = sql.connect(DBLOC)
    cmd = "select id, time, type, status, changetime, component, summary from ticket"
    if sel:
        cmd += f" where {' and '.join(sel)}"
    # breakpoint()
    data = getsql(con, cmd, args)
    result = []
    for item in data:
        new_item = [f'{item[0]:4}',
                    dt.datetime.fromtimestamp(item[1] / 1000000).strftime('%d-%m-%Y %H:%M:%S'),
                    item[2], item[3],
                    dt.datetime.fromtimestamp(item[4] / 1000000).strftime('%d-%m-%Y %H:%M:%S'),
                    item[5], item[6], '', '']
        result.append(new_item)
    # return data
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
        # if fnaam == "":
        #     self.meld = "Standaard waarden opgehaald"
        #     return
        self.naam = fnaam
        # self.read()

    # hopelijk heb ik de rest niet nodig
    # def read(self):
    #     "settings lezen"
    #     with closing(sql.connect(DBLOC)) as con:
    #         meld = self._read(con)
    #         self.exists = meld == ''

    # def _read(self, con):
    #     "get settings from database"
    #     con.row_factory = sql.Row
    #     try:
    #         data = getsql(con,
    #                       'select * from {0}_page order by "order"'.format(self.naam))
    #     except DataError as err:
    #         self.meld = "{} bestaat niet ({})".format(self.naam, err)
    #         return
    #     self.kop = {}
    #     for row in data:
    #         self.kop[str(row["order"])] = (row["title"], row["link"])

    #     try:
    #         data = getsql(con, "select * from {0}_status".format(self.naam))
    #     except DataError as err:
    #         self.meld = "Er is iets misgegaan ({})".format(err)
    #         return
    #     self.stat = {}
    #     for row in data:
    #         self.stat[str(row["value"])] = (row["title"], row["order"], row["id"])

    #     try:
    #         data = getsql(con, "select * from {0}_soort".format(self.naam))
    #     except DataError as err:
    #         self.meld = "Er is iets misgegaan ({})".format(err)
    #         return
    #     self.cat = {}
    #     for row in data:
    #         self.cat[row["value"]] = (row["title"], row["order"], row["id"])

    # def write(self, srt):
    #     "settings terugschrijven"
    #     with closing(sql.connect(DBLOC)) as con:
    #         if self.exists:
    #             rtn = self._write_existing(con, srt)
    #         else:
    #             rtn = self._write_new(con, srt)
    #         if rtn:
    #             con.rollback()
    #             raise DataError(rtn)
    #         else:
    #             con.commit()

    # def _write_existing(self, con, srt):
    #     "modify existing settings in datadase"
    #     con.row_factory = sql.Row
    #     if srt == 'kop':
    #         _pages = getsql(con,
    #                         'select * from {0}_page order by "order"'.format(self.naam))
    #         rtn = 0
    #         for item in _pages:
    #             idx = str(item["order"])
    #             if self.kop[idx] != (item["title"], item["link"]):
    #                 rtn = doesql(con, "update {}_page set title = ?,"
    #                              ' link = ? where "order" = ?'.format(self.naam),
    #                              (self.kop[idx], item['link'], idx))
    #                 if rtn:
    #                     break
    #     elif srt == 'stat':
    #         rtn = doesql(con, 'delete from {0}_status'.format(self.naam), None)
    #         if not rtn:
    #             complete_ids(self.stat)
    #             for key, value in self.stat.items():
    #                 rtn = doesql(con, 'insert into {0}_status (id, value, '
    #                              'title, "order") values (?, ?, ?, ?)'.format(self.naam),
    #                              (value[2], key, value[0], value[1]))
    #                 if rtn:
    #                     break
    #     elif srt == 'cat':
    #         rtn = doesql(con, "delete from {0}_soort".format(self.naam), None)
    #         if not rtn:
    #             complete_ids(self.cat)
    #             for key, value in self.cat.items():
    #                 rtn = doesql(con, 'insert into {0}_soort (id, value, '
    #                              'title, "order") values (?, ?, ?, ?)'.format(self.naam),
    #                              (value[2], key, value[0], value[1]))
    #                 if rtn:
    #                     break
    #     return rtn

    # def _write_new(self, con, srt):
    #     "initialize new settings in database"
    #     if srt == 'kop':
    #         for order, item in self.kop:
    #             rtn = doesql(con, "insert into {0}_page values"
    #                          ' (?,?,?,?)'.format(self.naam),
    #                          (order + 1, item[0], item[1], order))
    #             if rtn:
    #                 break
    #     return rtn

    # def get_statusid(self, waarde):
    #     "geef id bij statuscode of -tekst"
    #     for code, value in self.stat.items():
    #         text, sortkey, row_id = value
    #         ## if int(waarde) == key or str(waarde) == key or waarde == value[0]:
    #         if waarde == code or waarde == text:
    #             return row_id
    #     raise DataError("geen status bij code of omschrijving '{}' gevonden".format(
    #         waarde))

    # def get_soortid(self, waarde):
    #     "geef id bij soortcode of -tekst"
    #     for code, value in self.cat.items():
    #         text, sortkey, row_id = value
    #         if waarde == code or waarde == text:
    #             return row_id
    #     raise DataError("geen soort bij code of omschrijving '{}' gevonden".format(
    #         waarde))

    # def get_statustext(self, waarde):
    #     "geef tekst bij statuscode of -id"
    #     try:
    #         return self.stat[waarde][0]
    #     except KeyError:
    #         pass
    #     for text, sortkey, row_id in self.stat.values():
    #         if waarde == sortkey or waarde == row_id:
    #             return text
    #     raise DataError("Geen omschrijving gevonden bij statuscode of -id '{}'".format(
    #         waarde))

    # def get_soorttext(self, waarde):
    #     "geef tekst bij soortcode of -id"
    #     try:
    #         return self.cat[waarde][0]
    #     except KeyError:
    #         pass
    #     for text, sortkey, row_id in self.cat.values():
    #         if waarde == sortkey or waarde == row_id:
    #             return text
    #     raise DataError("Geen omschrijving gevonden bij soortcode of -id '{}'".format(
    #         waarde))


class Actie:
    """lijst alle gegevens van een bepaald item"""
    def __init__(self, naam, id_, user=None):
        # user is alleen voor API compatibilty
        self.meld = ''
        self.naam = naam
        ## if naam == 'Demo':
            ## naam = '_basic'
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

    # def nieuw(self):
    #     "nieuwe actie initialiseren"

    def read(self):
        "gegevens lezen van een bepaalde actie"
        data = getsql(self.con, "select id, type, time, changetime, status, resolution,"
                      " summary, description from ticket where id = ?", (self.id,))
        if len(data) == 0:
            self.exists = False
            return
        for item in data:
            self.id = f'{item[0]:4}'
            self.soort = item[1]
            self.datum = dt.datetime.fromtimestamp(item[2] / 1000000).strftime('%d-%m-%Y %H:%M:%S')
            self.updated = dt.datetime.fromtimestamp(item[3] / 1000000).strftime('%d-%m-%Y %H:%M:%S')
            self.status, self.result, self.titel, self.melding = item[4:]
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

    # def get_statustext(self):
    #     "geef tekst bij statuscode"
    #     return self.status

    # def get_soorttext(self):
    #     "geef tekst bij soortcode"
    #     return self.soort

    # def set_status(self, waarde):
    #     "stel status in (code of tekst) met controle a.h.v. project settings"
    #     raise DataError('Illegal operation: set status')

    # def set_soort(self, waarde):
    #     "stel soort in (code of tekst) met controle a.h.v. project settings"
    #     raise DataError('Illegal operation: set type')

    # def set_arch(self, waarde):
    #     "stel archiefstatus in - garandeert dat dat een boolean waarde wordt"
    #     raise DataError('Illegal operation: set archive')

    # def write(self):
    #     "actiegegevens (terug)schrijven"
    #     raise DataError('Illegal operation: update action')

    def cleanup(self):                           # compatibility with dml_xml.py
        "images opruimen"

    # def list(self):
    #     "actiegegevens uitlijsten"
    #     datum = format_date(self.datum)
    #     result = [f"{self.status} {self.soort} {self.id} gemeld op {datum}"]
    #     result.append(f"Titel: {self.titel}")
    #     result.append(f"Melding: {self.melding}")
    #     result.append("Verslag:")
    #     for date, text in self.events:
    #         result.append("\t {} - {}".format(date, text))
    #     if self.result:
    #         result.append(f"Actie is afgehandeld als {self.result}")
    #     # for now
    #     return result

"""Datenbank-Zugriff (SQLite).

Alle Daten werden dauerhaft in der Datei daten/workout.db gespeichert.
Jede Funktion öffnet eine eigene Verbindung - einfach und sicher.
Die Funktionsnamen sind dieselben wie in database_test.py.

Zurücksetzen auf Beispieldaten: Server stoppen, daten/workout.db löschen, neu starten.
"""
import random
import sqlite3
from contextlib import contextmanager

from config import DB_DATEI

# Spalten, die beim Speichern geändert werden dürfen
UEBUNG_FELDER = ('name', 'wiederholungen', 'video')
STATION_FELDER = ('nummer', 'name', 'modus', 'dauer_sekunden', 'aktuelle_uebung_id')


@contextmanager
def verbindung():
    conn = sqlite3.connect(DB_DATEI)
    conn.row_factory = sqlite3.Row          # Zeilen wie Dictionaries benutzen
    conn.execute('PRAGMA foreign_keys = ON')
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Tabellen anlegen und beim ersten Start Beispieldaten einfügen."""
    with verbindung() as conn:
        conn.executescript('''
            CREATE TABLE IF NOT EXISTS uebungen (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                name            TEXT NOT NULL,
                wiederholungen  INTEGER NOT NULL DEFAULT 10,
                video           TEXT                 -- Dateiname im Ordner videos/
            );
            CREATE TABLE IF NOT EXISTS stationen (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                nummer              INTEGER NOT NULL UNIQUE,
                name                TEXT NOT NULL DEFAULT '',
                modus               TEXT NOT NULL DEFAULT 'zufall'
                                    CHECK (modus IN ('zufall', 'fest')),
                dauer_sekunden      INTEGER NOT NULL DEFAULT 60,
                aktuelle_uebung_id  INTEGER REFERENCES uebungen(id) ON DELETE SET NULL
            );
            CREATE TABLE IF NOT EXISTS station_uebungen (
                station_id  INTEGER NOT NULL REFERENCES stationen(id) ON DELETE CASCADE,
                uebung_id   INTEGER NOT NULL REFERENCES uebungen(id) ON DELETE CASCADE,
                PRIMARY KEY (station_id, uebung_id)
            );
        ''')
        if conn.execute('SELECT COUNT(*) FROM uebungen').fetchone()[0] == 0:
            _beispieldaten(conn)


def _beispieldaten(conn):
    uebungen = [
        ('Liegestütze', 12, 'liegestuetze.mp4'),
        ('Plank', 1, 'plank.mp4'),
        ('Burpees', 10, 'Burpees.mp4'),
        ('Kniebeugen', 10, 'Knieboegen.mp4'),
        ('Hampelmann', 10, 'jumping_jacks.mp4'),
        ('Crunches', 15, 'crunch.mp4'),
    ]
    conn.executemany('INSERT INTO uebungen (name, wiederholungen, video) VALUES (?, ?, ?)', uebungen)

    # (nummer, name, Übungs-IDs, aktuelle Übung)
    stationen = [
        (1, 'Oberkörper', [1, 2, 3], 1),
        (2, 'Beine', [3, 4], 4),
    ]
    for nummer, name, uebung_ids, aktuell in stationen:
        cur = conn.execute('INSERT INTO stationen (nummer, name, aktuelle_uebung_id) VALUES (?, ?, ?)',
                           (nummer, name, aktuell))
        conn.executemany('INSERT INTO station_uebungen VALUES (?, ?)',
                         [(cur.lastrowid, u) for u in uebung_ids])


def _speichern(conn, tabelle, erlaubt, daten, zeilen_id):
    """Gemeinsame Logik: INSERT (zeilen_id=None) oder UPDATE.

    Nur die übergebenen Felder werden geschrieben. Fehlende Felder behalten
    beim Ändern ihren alten Wert bzw. beim Anlegen den Standardwert der Tabelle.
    """
    felder = [f for f in erlaubt if f in daten]
    werte = [daten[f] for f in felder]
    if zeilen_id is None:
        if not felder:
            return conn.execute(f'INSERT INTO {tabelle} DEFAULT VALUES').lastrowid
        platzhalter = ', '.join('?' for _ in felder)
        cur = conn.execute(f'INSERT INTO {tabelle} ({", ".join(felder)}) VALUES ({platzhalter})', werte)
        return cur.lastrowid
    if felder:
        zuweisung = ', '.join(f'{f} = ?' for f in felder)
        conn.execute(f'UPDATE {tabelle} SET {zuweisung} WHERE id = ?', (*werte, zeilen_id))
    return zeilen_id


# ---------------------------------------------------------------- Übungen

def alle_uebungen():
    with verbindung() as conn:
        return [dict(z) for z in conn.execute('SELECT * FROM uebungen ORDER BY name')]


def uebung_holen(uebung_id):
    with verbindung() as conn:
        zeile = conn.execute('SELECT * FROM uebungen WHERE id = ?', (uebung_id,)).fetchone()
        return dict(zeile) if zeile else None


def uebung_speichern(daten, uebung_id=None):
    """Neue Übung anlegen (uebung_id=None) oder bestehende ändern. Gibt die ID zurück."""
    with verbindung() as conn:
        return _speichern(conn, 'uebungen', UEBUNG_FELDER, daten, uebung_id)


def uebung_loeschen(uebung_id):
    # ON DELETE CASCADE / SET NULL entfernt die Übung auch aus den Stationen
    with verbindung() as conn:
        conn.execute('DELETE FROM uebungen WHERE id = ?', (uebung_id,))


# ---------------------------------------------------------------- Stationen

def alle_stationen():
    with verbindung() as conn:
        return [dict(z) for z in conn.execute('SELECT * FROM stationen ORDER BY nummer')]


def station_nach_nummer(nummer):
    with verbindung() as conn:
        zeile = conn.execute('SELECT * FROM stationen WHERE nummer = ?', (nummer,)).fetchone()
        return dict(zeile) if zeile else None


def _station_nach_id(station_id):
    with verbindung() as conn:
        zeile = conn.execute('SELECT * FROM stationen WHERE id = ?', (station_id,)).fetchone()
        return dict(zeile) if zeile else None


def station_speichern(daten, station_id=None):
    """Neue Station anlegen (station_id=None) oder bestehende ändern. Gibt die ID zurück."""
    with verbindung() as conn:
        return _speichern(conn, 'stationen', STATION_FELDER, daten, station_id)


def station_loeschen(station_id):
    with verbindung() as conn:
        conn.execute('DELETE FROM stationen WHERE id = ?', (station_id,))


def modus_setzen(station_id, modus):
    with verbindung() as conn:
        conn.execute('UPDATE stationen SET modus = ? WHERE id = ?', (modus, station_id))


def aktuelle_uebung_setzen(station_id, uebung_id):
    with verbindung() as conn:
        conn.execute('UPDATE stationen SET aktuelle_uebung_id = ? WHERE id = ?', (uebung_id, station_id))


def station_uebungen(station_id):
    """Alle Übungen, die an dieser Station erlaubt sind."""
    with verbindung() as conn:
        return [dict(z) for z in conn.execute(
            'SELECT u.* FROM uebungen u JOIN station_uebungen su ON su.uebung_id = u.id '
            'WHERE su.station_id = ? ORDER BY u.name', (station_id,))]


def station_uebungen_setzen(station_id, uebung_ids):
    with verbindung() as conn:
        conn.execute('DELETE FROM station_uebungen WHERE station_id = ?', (station_id,))
        conn.executemany('INSERT INTO station_uebungen VALUES (?, ?)', [(station_id, u) for u in uebung_ids])


def zufaellige_uebung(station_id):
    """Wählt per Zufall eine Übung der Station aus - möglichst nicht dieselbe wie vorher."""
    station = _station_nach_id(station_id)
    if station is None:
        return None
    kandidaten = station_uebungen(station_id)
    if not kandidaten:
        return None
    if len(kandidaten) > 1:
        kandidaten = [u for u in kandidaten if u['id'] != station['aktuelle_uebung_id']]
    gewaehlt = random.choice(kandidaten)
    aktuelle_uebung_setzen(station_id, gewaehlt['id'])
    return gewaehlt

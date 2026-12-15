# Workout Generator

Touch-optimierte Web-App für das Zirkeltraining im Sportunterricht (Industrieschule Chemnitz).
An jeder Trainingsstation zeigt ein iPad eine zufällig gewählte Übung als MP4-Video mit Timer
und Wiederholungen. Die Lehrkraft verwaltet Übungen und Stationen über die Master-Ansicht.

Ein Server läuft im Schulnetz, alle Geräte öffnen die App einfach im Browser (Safari) –
eine Installation auf den iPads ist nicht nötig.

```
Lehrkraft-Gerät (Master)              Station-iPads (Schüler)
http://<server>:8080/master           http://<server>:8080/station/1 ... /n
            \                                  /
             \_______  WLAN / Schulnetz  _____/
                             |
                 Server: Python + NiceGUI + SQLite
```

## Installation (einmalig)

Voraussetzung: Python 3.11 oder neuer.

**Windows**
```bash
python -m venv venv
venv\Scripts\activate
pip install nicegui
```

**Linux (VM `projekt-gr1`)**
```bash
python3 -m venv venv
source venv/bin/activate
pip install nicegui
```

## Starten

Immer aus dem Ordner `app` und mit aktiver venv:

```bash
cd app
python main.py
```

Danach im Browser öffnen:

| Ansicht | Adresse |
|---|---|
| Startseite | `http://<IP>:8080/` |
| Lehrkraft (Master) | Startseite → „Master-Tablet“ → PIN eingeben |
| Station | `http://<IP>:8080/station/1` (bzw. 2, 3, …) |

Die IP-Adresse steht unten auf der Startseite. Unter Windows beim ersten Start die Firewall-Freigabe erlauben.
Beenden mit `Strg+C`.

**PIN:** Standard ist `1234` (`MASTER_PIN` in `app/config.py`). Ohne PIN leitet `/master` zur Startseite um.
Über „Abmelden“ oben rechts im Master wird die Anmeldung wieder aufgehoben.

**Tipp iPad:** In Safari „Zum Home-Bildschirm“ hinzufügen und mit *Geführter Zugriff*
(Einstellungen → Bedienungshilfen) das iPad auf die Station sperren.

## Bedienung

**Master (`/master`)**
- Tab *Stationen*: Karten mit Nummer, Name, aktueller Übung und Timer; Zufallsmodus pro Station
  oder für alle; Station anlegen, bearbeiten (Übungen zuordnen, feste Übung, Timer), löschen.
- Tab *Übungen*: Übungen anlegen, bearbeiten, löschen. Das Kamera-Symbol zeigt, ob ein Video vorhanden ist.

**Station (`/station/<n>`)**
- Kopfzeile: Stationsnummer, Körperteil, Übung
- Links das Video (Start per Play-Button), rechts Timer mit Start/Pause/Zurücksetzen und die Wiederholungen
- *Zufallsmodus*: „Übung würfeln“ oder „Liste“ (Übung selbst wählen)
- *Fest-Modus*: Übung ist von der Lehrkraft festgelegt, Würfeln gesperrt

Änderungen der Lehrkraft erscheinen an den Stationen nach ca. 0,5 s, gewürfelte Übungen im Master nach ca. 1 s.

## Projektstruktur

| Datei | Aufgabe |
|---|---|
| `app/main.py` | Startpunkt: Datenbank anlegen, Videos freigeben, Server starten |
| `app/config.py` | Einstellungen: Port, PIN, Farben, Ordner |
| `app/database.py` | Datenbank (SQLite) – Übungen und Stationen dauerhaft speichern |
| `app/database_test.py` | Alte Testdaten im Speicher (nicht mehr eingebunden, nur als Referenz) |
| `app/sync.py` | Synchronisation Master ↔ Stationen (Versionszähler) |
| `app/pages/start.py` | Startseite: Auswahl Lehrkraft / Station |
| `app/pages/master_view.py` | Verwaltung für die Lehrkraft |
| `app/pages/station_view.py` | Ansicht an der Station (Video, Timer, Würfeln) |
| `app/pages/theme.py` | Farben und Touch-Optimierung |
| `app/videos/` | MP4-Dateien der Übungen |
| `app/daten/workout.db` | Datenbank (wird beim ersten Start automatisch erstellt, nicht im Git) |

## Datenmodell

```
uebungen              stationen                       station_uebungen
--------              ---------                       ----------------
id                    id                              station_id  → stationen.id  (CASCADE)
name                  nummer (eindeutig)              uebung_id   → uebungen.id   (CASCADE)
wiederholungen        name
video                 modus ('zufall' | 'fest')
                      dauer_sekunden
                      aktuelle_uebung_id → uebungen.id (SET NULL)
```

Fremdschlüssel sind aktiv (`PRAGMA foreign_keys = ON`): Wird eine Übung gelöscht, verschwindet sie
automatisch aus allen Stationen.

**Zurücksetzen auf Beispieldaten:** Server stoppen, `app/daten/workout.db` löschen, neu starten.
Das ist auch nötig, wenn sich das Tabellen-Schema ändert.

## Videos für das iPad

- Format **MP4 mit H.264-Codec** (wird von Safari auf dem iPad abgespielt)
- Dateien in `app/videos/` ablegen und den Dateinamen bei der Übung eintragen
- Videos starten nicht automatisch und laufen nicht in Schleife

## Branches

| Branch | Inhalt |
|---|---|
| `main` | stabiler Stand |
| `feature/frontend` | Oberfläche (Start, Master, Station) |
| `feature/backend` | Datenbank und Server-Logik |

Arbeit immer in einem Feature-Branch, Zusammenführen nach `main` per Pull Request.

## Häufige Probleme

| Problem | Lösung |
|---|---|
| `ModuleNotFoundError: nicegui` | venv aktivieren bzw. in VS Code den Interpreter `venv` auswählen |
| `ModuleNotFoundError: database` | Nicht die Seite direkt starten, sondern `python main.py` im Ordner `app` |
| iPad erreicht den Server nicht | Läuft `python main.py`? Gleiches Netz? Firewall? Prüfen mit `curl -I http://localhost:8080` |
| Änderungen nicht sichtbar | Server mit `Strg+C` stoppen und neu starten, Seite mit `Strg+F5` neu laden |
| Fehler nach Änderung am Schema | `app/daten/workout.db` löschen und neu starten |

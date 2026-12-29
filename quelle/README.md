# Quelldateien von Skibüechli

| Datei | Inhalt |
|---|---|
| `app.html` | Oberfläche und Logik der App, hier wird geändert |
| `build.py` | baut daraus `../index.html` (Anmeldung, Supabase, Offline-Betrieb, Export) |
| `setup.sql`, `update.sql`, `wachhalten.sql` | Datenbank in Supabase |
| `Anleitung.md` | Einrichtung |
| `icon.svg` | Vorlage der App-Symbole |

Bauen: `python3 quelle/build.py`

Tests: `python3 quelle/tests/test_app.py` (laufen auf GitHub nach jedem Upload nach `main`)

`../index.html` nicht direkt bearbeiten, sie wird beim Bauen überschrieben.
In `setup.sql` bleibt der Platzhalter `familie@example.com` stehen: Das Repository ist öffentlich.

# Skibüechli einrichten

## 1. Supabase (Datenbank)
1. Auf supabase.com registrieren, **New project** (Region z. B. Zürich).
2. **SQL Editor**: Inhalt von `setup.sql` einfügen, E-Mail-Adresse ersetzen, **Run**.
3. **Authentication > Users > Add user > Create new user**: gleiche E-Mail, starkes Passwort, "Auto Confirm User" aktiv.
4. **Authentication > Sign In / Providers**: "Allow new users to sign up" **ausschalten**.
5. Project URL (Button **Connect**) und Publishable Key (**Project Settings > API Keys**) in `app/config.js` eintragen.

## 2. GitHub Pages (Hosting)
1. Auf github.com ein neues **öffentliches** Repository anlegen, z. B. `skitage`.
2. **Add file > Upload files**: alle Dateien **aus** dem Ordner `app` hochladen (nicht den Ordner selbst).
3. **Settings > Pages**: "Deploy from a branch", Branch `main`, Ordner `/ (root)`, **Save**.
4. Nach ein paar Minuten läuft die App unter `https://BENUTZERNAME.github.io/skitage/`.

## 3. iPhone
Link in Safari öffnen > **Teilen > Zum Home-Bildschirm**. App vom Home-Bildschirm starten und einmal anmelden.

## Weckruf gegen die Supabase-Pause
Kostenlose Supabase-Projekte werden bei zu wenig Datenbankaktivität während einer Woche angehalten.
1. Supabase **SQL Editor**: Inhalt von `wachhalten.sql` einfügen, **Run**.
2. GitHub-Repository: **Add file > Create new file**, als Namen `.github/workflows/wachhalten.yml` eintippen, Inhalt von `wachhalten.yml` einfügen, **Commit changes**.
3. Reiter **Actions** > **Supabase wachhalten** > **Run workflow**. Ein grüner Haken heisst: funktioniert.

Schlägt der Lauf fehl, schickt GitHub eine E-Mail. Warnt Supabase trotzdem vor einer Pause, das Projekt im Dashboard öffnen.

## Update einer bestehenden Installation
`index.html` und `sw.js` auf GitHub hochladen. `config.js` nicht überschreiben.
`update.sql` ist nur nötig, wenn `setup.sql` vor der Funktion mit den Saisonpreisen ausgeführt wurde.

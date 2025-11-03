# Acceptance-Tests für Debatti.ch

## Voraussetzungen
- Browser mit Mikrofon-Zugriff (Chrome, Edge empfohlen)
- Aktive Internetverbindung
- OPENAI_API_KEY konfiguriert

## Test 1: 3-Sekunden Probeaufnahme → Transkript erscheint

1. Öffnen Sie Debatti.ch im Browser
2. Erlauben Sie den Mikrofon-Zugriff, wenn gefragt
3. Klicken Sie auf "Aufnahme starten" (gelber Button)
4. Sprechen Sie einen kurzen Satz (z.B. "Dies ist ein Test der Aufnahmefunktion")
5. Klicken Sie nach 3 Sekunden auf "Stopp"

**Erwartetes Ergebnis:**
- Der Ladeindikator erscheint kurz
- Im Transkript-Bereich erscheint: "Sie: [Ihr gesprochener Text]"
- Der Text sollte korrekt transkribiert sein (auf Deutsch)

**Status:** ⬜ Bestanden / ⬜ Fehlgeschlagen

---

## Test 2: GPT-Antwort (Deutsch) in < 3 s

1. Nach erfolgreicher Transkription (Test 1)
2. Beobachten Sie die Ladezeit

**Erwartetes Ergebnis:**
- Innerhalb von 3 Sekunden erscheint:
  - Abschnitt "Sparringspartner" mit einer deutschen Antwort
  - Abschnitt "Feedback" mit 3 Bulletpoints
- Die Antwort passt zum gewählten Modus (Verhandlung/Verkauf)
- Der Ton entspricht dem Härtegrad (1 = Fair, 2 = Hart, 3 = Sehr Hart)
- Rundenzähler erhöht sich auf "Runde 1 / 10"

**Status:** ⬜ Bestanden / ⬜ Fehlgeschlagen

---

## Test 3: TTS abspielbar

1. Nach erfolgreicher GPT-Antwort (Test 2)
2. Klicken Sie auf den Button "Abspielen" (▶️) im Sparringspartner-Bereich

**Erwartetes Ergebnis:**
- Audio wird abgespielt
- Die Stimme spricht den Text der Sparringspartner-Antwort
- Die Ausgabe ist auf Deutsch
- Die Audioqualität ist klar und verständlich

**Status:** ⬜ Bestanden / ⬜ Fehlgeschlagen

---

## Test 4: Zähler steigt bis 10; danach Hinweis

1. Wiederholen Sie Test 1-2 insgesamt 10 Mal
2. Beobachten Sie den Rundenzähler nach jeder Runde
3. Versuchen Sie nach der 10. Runde eine weitere Aufnahme zu starten

**Erwartetes Ergebnis:**
- Rundenzähler zeigt nach jeder Runde: "Runde X / 10" (X = 1-10)
- Nach Runde 10:
  - Button "Aufnahme starten" ist deaktiviert (ausgegraut)
  - Fehlermeldung erscheint: "Session-Limit erreicht. Sie haben 10 Runden absolviert."
- Export-Button ist aktiv und kann angeklickt werden

**Status:** ⬜ Bestanden / ⬜ Fehlgeschlagen

---

## Zusätzliche Tests (Optional)

### Test 5: Export-Funktion
1. Nach mindestens einer Runde
2. Klicken Sie auf "Transkript exportieren (.txt)"

**Erwartetes Ergebnis:**
- Eine .txt-Datei wird heruntergeladen
- Dateiname: `debatti_session_[session-id].txt`
- Inhalt enthält:
  - Session-Informationen (Erstellt, Anzahl Runden)
  - Alle Runden mit Transkript, Antwort und Feedback
  - Zeitstempel und Modus/Härtegrad pro Runde

**Status:** ⬜ Bestanden / ⬜ Fehlgeschlagen

### Test 6: Modus-Wechsel
1. Wählen Sie "Verkaufen hochwertiger Produkte" statt "Verhandeln"
2. Wählen Sie Härtegrad 3 (Sehr Hart)
3. Führen Sie eine Aufnahme durch

**Erwartetes Ergebnis:**
- GPT-Antwort passt zum Verkaufs-Kontext
- Ton ist härter und fordernder als bei Stufe 1 oder 2

**Status:** ⬜ Bestanden / ⬜ Fehlgeschlagen

---

## Fehlerbehebung

### Mikrofon funktioniert nicht
- Überprüfen Sie die Browser-Berechtigungen
- Stellen Sie sicher, dass kein anderes Programm das Mikrofon blockiert
- Testen Sie in einem anderen Browser (Chrome/Edge)

### Transkription fehlgeschlagen
- Überprüfen Sie die Internetverbindung
- Stellen Sie sicher, dass OPENAI_API_KEY korrekt konfiguriert ist
- Prüfen Sie die Browser-Konsole auf Fehlermeldungen

### TTS wird nicht abgespielt
- Überprüfen Sie die Browser-Audio-Einstellungen
- Stellen Sie sicher, dass der Browser Audio abspielen darf
- Prüfen Sie die Lautstärke-Einstellungen

---

## Zusammenfassung

Alle Tests bestanden: ⬜ JA / ⬜ NEIN

Bemerkungen:
_________________________________________
_________________________________________
_________________________________________

# Debatti.ch - Voice-Sparring-Plattform

## Übersicht
Debatti.ch ist eine Flask-basierte Web-App für Sprach-Sparring im Bereich Verhandlung und Verkauf. Die Plattform ermöglicht Einzelpersonen das Training von schwierigen Gesprächssituationen mit einem KI-Sparringspartner.

## Letzte Änderungen
- **03.11.2025**: Design-Update mit neuen Farben
  - Neue Farbpalette: Gold #CEAF94, Violett #681088, Weiss #F5F7FA
  - Modernes Gradient-Design mit professionellem Look
  - Schwert-Logo als Favicon
  - XSS-Sicherheit und Backend-Validierung verbessert
- **03.11.2025**: Initiales MVP erstellt
  - Flask-Backend mit OpenAI-Integration (Whisper, GPT-4, TTS)
  - Browser-basierte Audio-Aufnahme mit MediaRecorder
  - Session-Management mit 10-Runden-Limit
  - Export-Funktion für Transkripte
  - JSON-Logging mit MESZ-Zeitstempel

## Projekt-Architektur

### Backend (Flask)
- **app.py**: Haupt-Flask-Anwendung mit REST-API
  - `/api/session/new`: Neue Trainings-Session erstellen
  - `/api/upload_audio`: Audio zu Text via Whisper STT
  - `/api/reply`: GPT-4 Sparringspartner-Antworten
  - `/api/tts`: Text-to-Speech Audio-Generierung
  - `/api/export/<session_id>`: Session als .txt exportieren

### Frontend
- **templates/index.html**: Single-Page-Anwendung
- **static/css/style.css**: Modernes dunkles Design (Gold #CEAF94, Violett #681088, Weiss #F5F7FA)
- **static/js/app.js**: MediaRecorder-Integration, Session-Management
- **static/favicon32.png**: Schwert-Logo

### Datenstruktur
- **sessions.json**: Session-Speicherung mit Transkripten, Feedback und Logs

## Features

### Trainingsmodi
1. **Verhandlung**: Training für schwierige Verhandlungssituationen
2. **Verkauf**: Training für Verkaufsgespräche hochwertiger Produkte

### Härtegrade
- **Stufe 1**: Fair - Sachlich und direkt
- **Stufe 2**: Hart - Kritisch und fordernd (Standard)
- **Stufe 3**: Sehr Hart - Kompromisslos und bohrend

### Session-Management
- Max. 10 Runden pro Session
- Echtzeit-Transkription
- 3-Punkt-Feedback pro Runde
- Export als .txt-Datei
- Keine Accounts erforderlich (sessionbasiert)

## Technische Details

### Dependencies
- Flask 3.0.0 (Web-Framework)
- flask-cors 4.0.0 (CORS-Support)
- openai 1.54.0 (API-Client)
- httpx 0.27.0 (HTTP-Client, kompatibel mit openai 1.54.0)
- pytz 2024.1 (Zeitzonen, MESZ)

### Audio-Spezifikationen
- Format: webm/opus
- Sample-Rate: 48 kHz
- Kanäle: Mono
- Upload-Limit: 10 MB

### Secrets
- `OPENAI_API_KEY`: Erforderlich für Whisper, GPT-4, TTS
- `SESSION_SECRET`: Für Flask-Session (optional)

### Deployment
- Workflow: `flask_app`
- Port: 5000
- Host: 0.0.0.0 (alle Interfaces)

## Benutzer-Präferenzen
- Sprache: Deutsch (DE-CH, Schweizerisch)
- Ton: Direkt, sachlich, keine Floskeln
- Design: Minimalistisch, dunkel, Gold-Akzente
- No-Account-System: Datenschutz durch Session-basierte Speicherung

## Acceptance-Tests
1. ✓ 3-Sekunden Probeaufnahme → Transkript erscheint
2. ✓ GPT-Antwort (Deutsch) in < 3 s
3. ✓ TTS abspielbar
4. ✓ Zähler steigt bis 10; danach Hinweis: "Session-Limit erreicht"

## Entwicklungshinweise
- Keine Cron-Jobs oder Automations
- Session-Daten bleiben nur lokal (kein Cloud-Backup)
- Browser-Mikrofon-Zugriff erforderlich
- Optimiert für Chrome/Edge (MediaRecorder-Support)

import os
import json
import uuid
import hashlib
import jwt
import time
from datetime import datetime
from flask import Flask, request, jsonify, send_file, render_template
from flask_cors import CORS
from markupsafe import Markup
from openai import OpenAI
from io import BytesIO
import pytz

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024

client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))

SESSIONS_FILE = 'sessions.json'
MESZ = pytz.timezone('Europe/Zurich')

def load_sessions():
    if os.path.exists(SESSIONS_FILE):
        with open(SESSIONS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_sessions(sessions):
    with open(SESSIONS_FILE, 'w', encoding='utf-8') as f:
        json.dump(sessions, f, ensure_ascii=False, indent=2)

SYSTEM_PROMPTS = {
    "verhandlung": {
        1: "Du bist ein fairer, aber bestimmter Verhandlungspartner in einer schwierigen Situation. Stelle gezielte Gegenfragen und fordere Klarheit. Bleibe sachlich und direkt im Schweizer Ton (DE-CH). Antworte kurz und prägnant (max. 3 Sätze).",
        2: "Du bist ein harter Verhandlungspartner, der nicht leicht nachgibt. Stelle kritische Gegenfragen, hinterfrage Argumente und zeige Widerstand. Bleibe sachlich, aber fordernd im Schweizer Ton (DE-CH). Antworte kurz und direkt (max. 3 Sätze).",
        3: "Du bist ein sehr harter und anspruchsvoller Verhandlungspartner. Stelle bohrende Fragen, zeige deutlichen Widerstand und akzeptiere keine schwachen Argumente. Bleibe professionell, aber kompromisslos im Schweizer Ton (DE-CH). Antworte kurz und scharf (max. 3 Sätze)."
    },
    "verkauf": {
        1: "Du bist ein anspruchsvoller, aber fairer Käufer eines hochwertigen Produkts. Stelle kritische Fragen zu Wert, Qualität und Preis. Bleibe sachlich und direkt im Schweizer Ton (DE-CH). Antworte kurz und prägnant (max. 3 Sätze).",
        2: "Du bist ein sehr kritischer Käufer, der schwer zu überzeugen ist. Hinterfrage den Mehrwert, vergleiche mit Alternativen und zeige Skepsis. Bleibe sachlich, aber fordernd im Schweizer Ton (DE-CH). Antworte kurz und direkt (max. 3 Sätze).",
        3: "Du bist ein extrem anspruchsvoller Käufer, der jeden Aspekt hinterfragt. Stelle bohrende Fragen, zeige deutliche Skepsis und akzeptiere keine oberflächlichen Antworten. Bleibe professionell, aber kompromisslos im Schweizer Ton (DE-CH). Antworte kurz und scharf (max. 3 Sätze)."
    }
}

DEMO_SECRET = os.getenv("DEBATTI_SIGNING_KEY") or "change-me"
DEMO_CACHE = {}

def _fingerprint(req):
    raw = (req.headers.get('User-Agent','') + '|' + req.remote_addr).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()[:32]

def _is_demo(token: str):
    try:
        data = jwt.decode(token, DEMO_SECRET, algorithms=["HS256"])
        return data.get("typ") == "demo", data
    except Exception:
        return False, {}

def enforce_demo_limits(req, current_turn: int):
    auth = req.headers.get("Authorization", "")
    token = auth.split("Bearer ")[-1].strip() if "Bearer" in auth else None
    is_demo, data = _is_demo(token) if token else (False, {})
    max_seconds = 120 if is_demo else 300
    max_turns = 1 if is_demo else 10
    return is_demo, max_seconds, max_turns

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/sparring')
def sparring():
    return render_template('sparring.html')

@app.route('/impressum')
def impressum():
    return render_template('impressum.html')

@app.route('/datenschutz')
def datenschutz():
    return render_template('datenschutz.html')

@app.route('/sitemap')
def sitemap():
    return render_template('sitemap.html')

@app.route('/sitemap.xml')
def sitemap_xml():
    pages = [
        ("/", "daily"),
        ("/sparring", "daily"),
        ("/faq", "weekly"),
        ("/impressum", "monthly"),
        ("/datenschutz", "monthly"),
        ("/sitemap", "monthly")
    ]
    
    base_url = "https://debatti.ch"
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
    xml += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    
    for path, changefreq in pages:
        xml += '  <url>\n'
        xml += f'    <loc>{base_url}{path}</loc>\n'
        xml += f'    <changefreq>{changefreq}</changefreq>\n'
        xml += '  </url>\n'
    
    xml += '</urlset>'
    
    return xml, 200, {'Content-Type': 'application/xml'}

@app.route('/faq')
def faq():
    items = [
        {
            "id": "definition",
            "q": "Was gilt als Gesprächsrunde?",
            "a": """Eine Runde besteht aus <b>10 Zügen im Kontext</b>. Ein Zug: Du sprichst, drückst <i>Stopp</i>, die KI antwortet. Der Kontext bleibt über alle 10 Züge erhalten."""
        },
        {
            "id": "dauer",
            "q": "Wie lange darf ich pro Zug sprechen?",
            "a": "Bis zu 5 Minuten. Die KI antwortet erst nach Stopp. Bei 5 Minuten wird automatisch beendet (Hinweis erscheint)."
        },
        {
            "id": "zaehlung",
            "q": "Wann wird eine Runde gezählt?",
            "a": "Sobald der <b>erste KI-Antwortzug</b> der Runde erfolgreich ausgeliefert wurde. Abbrüche danach verfallen (keine Salami-Taktik)."
        },
        {
            "id": "modi",
            "q": "Welche Trainingsmodi gibt es?",
            "a": "Aktuell zwei: <b>Verhandeln in schwierigen Situationen</b> und <b>Verkaufen hochwertiger Produkte</b>. Härtegrad 1–3."
        },
        {
            "id": "technik",
            "q": "Welche Technik brauche ich?",
            "a": "Ein Browser mit Mikrofonzugriff. Audio läuft lokal auf, wir nutzen Whisper für Transkription und TTS für Antworten."
        },
        {
            "id": "datenschutz",
            "q": "Wie sieht es mit Datenschutz aus?",
            "a": "Wir speichern nur das Nötigste: anonyme Sitzungslogs (MESZ), optional deine E-Mail für den Zugangscode. Keine Weitergabe an Dritte ausser für die Zahlungsabwicklung."
        },
        {
            "id": "preise",
            "q": "Wie sieht das Preismodell aus?",
            "a": "Option A (Start): Einmalzahlung mit Runden-Kontingent. Option B (Credits) und Premium-Abo sind geplant. Aktuelle Preise auf der Startseite."
        },
        {
            "id": "support",
            "q": "Wie erreiche ich Support?",
            "a": "Einfach per E-Mail: <a href='mailto:koni@knbs.ch'>koni@knbs.ch</a>. Kurze Beschreibung + Screenshot hilft."
        },
        {
            "id": "einwand_zu_teuer",
            "q": "Das ist ja teuer – wieso sollte ich für KI-Training zahlen?",
            "a": "Weil <b>kostenloses Training nichts wert ist</b>. Debatti kontert in Echtzeit, mit Stimme und Kontext. Du bekommst Feedback, das du in einem echten Gespräch sofort einsetzen kannst. Wenn du dadurch <b>einen einzigen Kunden oder Verhandlungspartner mehr</b> überzeugst, hast du das Vielfache wieder drin."
        },
        {
            "id": "einwand_zu_kuenstlich",
            "q": "KI klingt doch unnatürlich. Was bringt mir das?",
            "a": "Die KI ist nicht da, um dich zu loben. Sie konfrontiert dich mit Widerstand, Gegenfragen, Unterbrüchen – genau wie reale Menschen. Du trainierst <b>Reaktionsgeschwindigkeit und Schlagfertigkeit</b>. Unangenehm? Ja. Wirksam? Auch ja."
        },
        {
            "id": "einwand_kein_zeit",
            "q": "Ich habe keine Zeit für sowas.",
            "a": "Dann brauchst du es am dringendsten. Eine Runde dauert rund <b>15 Minuten</b>. Dafür bekommst du ein Feedback, das dein Auftreten messbar verändert. Keine Seminartage, keine Folien – nur du und der Widerstand."
        },
        {
            "id": "einwand_fuer_profis",
            "q": "Ist das nicht nur was für Profis?",
            "a": "Nein. Es ist für Menschen mit Anspruch. Ob du verhandelst, verkaufst oder präsentierst: Wer überzeugt, gewinnt. Und wer übt, überzeugt. Punkt."
        },
        {
            "id": "einwand_feedback",
            "q": "Kann ich das Feedback speichern oder exportieren?",
            "a": "Ja. Du kannst jedes Transkript und alle KI-Kommentare als <b>.txt-Datei exportieren</b>. Damit siehst du, wie dein Stil sich über Zeit verändert. Fortschritt ist messbar – Ausreden nicht."
        }
    ]

    html_items = []
    for it in items:
        hay = (it["q"] + " " + it["a"]).lower().replace("<b>","").replace("</b>","").replace("<i>","").replace("</i>","")
        block = f"""
        <div id="{it['id']}" class="faq-item" data-hay="{hay}">
            <button class="faq-q"><span>{it['q']}</span><span class="chev">›</span></button>
            <div class="faq-a"><p class="lead">{it['a']}</p></div>
        </div>
        """
        html_items.append(block)

    return render_template("faq.html", faq_items=Markup("\n".join(html_items)))

@app.route('/demo/start', methods=['POST'])
def demo_start():
    fp = _fingerprint(request)
    if DEMO_CACHE.get(fp) and time.time() - DEMO_CACHE[fp] < 24*3600:
        return jsonify({"error": "Demo bereits genutzt. Danke für dein Interesse!"}), 429
    payload = {"typ": "demo", "fp": fp, "iat": int(time.time()), "exp": int(time.time()+24*3600)}
    token = jwt.encode(payload, DEMO_SECRET, algorithm="HS256")
    DEMO_CACHE[fp] = time.time()
    return jsonify({"token": token})

@app.route('/api/session/new', methods=['POST'])
def new_session():
    session_id = str(uuid.uuid4())
    sessions = load_sessions()
    sessions[session_id] = {
        "created_at": datetime.now(MESZ).isoformat(),
        "rounds": [],
        "round_count": 0
    }
    save_sessions(sessions)
    return jsonify({"session_id": session_id})

@app.route('/api/upload_audio', methods=['POST'])
def upload_audio():
    start_time = datetime.now()
    
    if 'audio' not in request.files:
        return jsonify({"error": "Keine Audio-Datei gefunden"}), 400
    
    audio_file = request.files['audio']
    
    try:
        transcript = client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file,
            language="de"
        )
        
        duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        
        return jsonify({
            "transcript": transcript.text,
            "duration_ms": duration_ms
        })
    
    except Exception as e:
        return jsonify({"error": f"Fehler bei der Transkription: {str(e)}"}), 500

@app.route('/api/reply', methods=['POST'])
def reply():
    start_time = datetime.now()
    
    data = request.json
    session_id = data.get('session_id')
    user_text = data.get('text')
    mode = data.get('mode', 'verhandlung')
    
    if mode not in ['verhandlung', 'verkauf']:
        return jsonify({"error": "Ungültiger Trainingsmodus"}), 400
    
    try:
        difficulty = int(data.get('difficulty', 2))
        if difficulty not in [1, 2, 3]:
            return jsonify({"error": "Ungültiger Härtegrad (1-3)"}), 400
    except (ValueError, TypeError):
        return jsonify({"error": "Ungültiger Härtegrad"}), 400
    
    sessions = load_sessions()
    if session_id not in sessions:
        return jsonify({"error": "Ungültige Session"}), 400
    
    session = sessions[session_id]
    
    is_demo, max_seconds, max_turns = enforce_demo_limits(request, session['round_count'])
    
    if session['round_count'] >= max_turns:
        error_msg = "Demo beendet. Testzug verbraucht." if is_demo else "Session-Limit erreicht"
        return jsonify({"error": error_msg, "is_demo": is_demo}), 402
    
    system_prompt = SYSTEM_PROMPTS[mode][difficulty]
    
    messages = [{"role": "system", "content": system_prompt}]
    
    for round_data in session['rounds']:
        messages.append({"role": "user", "content": round_data['user_text']})
        messages.append({"role": "assistant", "content": round_data['ai_response']})
    
    messages.append({"role": "user", "content": user_text})
    
    try:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=messages,
            max_tokens=150,
            temperature=0.8
        )
        
        ai_response = response.choices[0].message.content
        
        feedback_prompt = f"Analysiere diese Verhandlungs-/Verkaufsaussage kurz und gib genau 3 konkrete Verbesserungsvorschläge als Bulletpoints:\n\n{user_text}"
        
        feedback_response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "Du bist ein Experte für Verkaufs- und Verhandlungstechnik. Gib präzise, umsetzbare Tipps in 3 kurzen Bulletpoints auf Deutsch (DE-CH)."},
                {"role": "user", "content": feedback_prompt}
            ],
            max_tokens=200,
            temperature=0.7
        )
        
        feedback = feedback_response.choices[0].message.content
        
        duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        
        round_data = {
            "round": session['round_count'] + 1,
            "timestamp": datetime.now(MESZ).isoformat(),
            "user_text": user_text,
            "ai_response": ai_response,
            "feedback": feedback,
            "mode": mode,
            "difficulty": difficulty,
            "duration_ms": duration_ms
        }
        
        session['rounds'].append(round_data)
        session['round_count'] += 1
        sessions[session_id] = session
        save_sessions(sessions)
        
        response_data = {
            "response": ai_response,
            "feedback": feedback,
            "round": session['round_count'],
            "duration_ms": duration_ms
        }
        
        if is_demo:
            response_data["demo_finished"] = True
        
        return jsonify(response_data)
    
    except Exception as e:
        return jsonify({"error": f"Fehler bei der Antwort: {str(e)}"}), 500

@app.route('/api/tts', methods=['POST'])
def tts():
    data = request.json
    text = data.get('text')
    
    if not text:
        return jsonify({"error": "Kein Text angegeben"}), 400
    
    try:
        response = client.audio.speech.create(
            model="tts-1",
            voice="onyx",
            input=text,
            response_format="mp3"
        )
        
        audio_stream = BytesIO(response.content)
        audio_stream.seek(0)
        
        return send_file(
            audio_stream,
            mimetype='audio/mpeg',
            as_attachment=False
        )
    
    except Exception as e:
        return jsonify({"error": f"Fehler bei TTS: {str(e)}"}), 500

@app.route('/api/export/<session_id>', methods=['GET'])
def export_session(session_id):
    sessions = load_sessions()
    
    if session_id not in sessions:
        return jsonify({"error": "Session nicht gefunden"}), 404
    
    session = sessions[session_id]
    
    export_text = f"Debatti.ch - Trainings-Session Export\n"
    export_text += f"Erstellt: {session['created_at']}\n"
    export_text += f"Anzahl Runden: {session['round_count']}\n"
    export_text += "=" * 80 + "\n\n"
    
    for round_data in session['rounds']:
        export_text += f"RUNDE {round_data['round']} - {round_data['timestamp']}\n"
        export_text += f"Modus: {round_data['mode'].upper()} | Härtegrad: {round_data['difficulty']}\n"
        export_text += "-" * 80 + "\n\n"
        export_text += f"SIE:\n{round_data['user_text']}\n\n"
        export_text += f"SPARRINGSPARTNER:\n{round_data['ai_response']}\n\n"
        export_text += f"FEEDBACK:\n{round_data['feedback']}\n\n"
        export_text += "=" * 80 + "\n\n"
    
    return export_text, 200, {
        'Content-Type': 'text/plain; charset=utf-8',
        'Content-Disposition': f'attachment; filename=debatti_session_{session_id[:8]}.txt'
    }

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)

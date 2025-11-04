import os
import json
import uuid
from datetime import datetime
from flask import Flask, request, jsonify, send_file, render_template
from flask_cors import CORS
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

@app.route('/faq')
def faq():
    return render_template('faq.html')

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
    
    if session['round_count'] >= 10:
        return jsonify({"error": "Session-Limit erreicht"}), 400
    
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
        
        return jsonify({
            "response": ai_response,
            "feedback": feedback,
            "round": session['round_count'],
            "duration_ms": duration_ms
        })
    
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

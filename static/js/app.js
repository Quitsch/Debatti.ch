let mediaRecorder;
let audioChunks = [];
let sessionId = null;
let currentRound = 0;
let currentDifficulty = 2;
let audioBlob = null;
const isDemo = new URLSearchParams(location.search).get('demo') === '1';
let demoToken = localStorage.getItem('debatti_demo_token');

function authHeaders() {
    const h = {'Content-Type': 'application/json'};
    if (isDemo && demoToken) h['Authorization'] = 'Bearer ' + demoToken;
    return h;
}

if (isDemo) {
    console.log('Demo-Modus aktiviert');
    const demoBadge = document.getElementById('demoBadge');
    if (demoBadge) {
        demoBadge.style.display = 'inline-block';
    }
}

function showDemoModal() {
    const html = `
    <div class="card" style="max-width:520px;margin:0 auto;text-align:center">
      <div class="h2">Testzug abgeschlossen</div>
      <p class="lead">Gut. Du bist dran für echte Runden: 10 Züge pro Runde, mit vollem Kontext.</p>
      <div class="cta-row" style="margin-top:10px">
        <button class="btn btn-primary" onclick="location.href='/'">10 Runden freischalten</button>
        <button class="btn" onclick="location.href='/'">Zur Übersicht</button>
        <button class="btn" onclick="location.href='/faq'">FAQ</button>
      </div>
    </div>`;
    const host = document.createElement('div');
    host.style = "position:fixed;inset:0;background:rgba(0,0,0,.4);display:flex;align-items:center;justify-content:center;z-index:9999";
    host.innerHTML = html;
    document.body.appendChild(host);
}

const recordBtn = document.getElementById('btnRecord');
const stopBtn = document.getElementById('btnStop');
const recordingIndicator = document.getElementById('recording-indicator');
const transcriptArea = document.getElementById('transcript-area');
const responseSection = document.getElementById('response-section');
const responseText = document.getElementById('response-text');
const feedbackSection = document.getElementById('feedback-section');
const feedbackText = document.getElementById('feedback-text');
const playAudioBtn = document.getElementById('play-audio-btn');
const audioPlayer = document.getElementById('audio-player');
const exportBtn = document.getElementById('export-btn');
const errorMessage = document.getElementById('error-message');
const loading = document.getElementById('loading');
const modeSelect = document.getElementById('mode');
const currentRoundDisplay = document.getElementById('current-round');
const difficultyButtons = document.querySelectorAll('.opt');

async function initSession() {
    try {
        const response = await fetch('/api/session/new', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        const data = await response.json();
        sessionId = data.session_id;
        console.log('Session erstellt:', sessionId);
    } catch (error) {
        showError('Fehler beim Erstellen der Session: ' + error.message);
    }
}

function showError(message) {
    errorMessage.textContent = message;
    errorMessage.classList.remove('hidden');
    setTimeout(() => {
        errorMessage.classList.add('hidden');
    }, 5000);
}

function showLoading() {
    loading.classList.remove('hidden');
}

function hideLoading() {
    loading.classList.add('hidden');
}

difficultyButtons.forEach(btn => {
    btn.addEventListener('click', () => {
        difficultyButtons.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentDifficulty = parseInt(btn.dataset.level);
    });
});

let recordingTimeout = null;

recordBtn.addEventListener('click', async () => {
    const maxTurns = isDemo ? 1 : 10;
    if (currentRound >= maxTurns) {
        showError('Session-Limit erreicht. Sie haben bereits ' + maxTurns + ' Runden absolviert.');
        return;
    }

    try {
        const stream = await navigator.mediaDevices.getUserMedia({ 
            audio: {
                sampleRate: 48000,
                channelCount: 1,
                echoCancellation: true,
                noiseSuppression: true
            } 
        });

        mediaRecorder = new MediaRecorder(stream, {
            mimeType: 'audio/webm;codecs=opus'
        });

        audioChunks = [];

        mediaRecorder.ondataavailable = (event) => {
            if (event.data.size > 0) {
                audioChunks.push(event.data);
            }
        };

        mediaRecorder.onstop = async () => {
            if (recordingTimeout) {
                clearTimeout(recordingTimeout);
                recordingTimeout = null;
            }
            audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
            await processAudio(audioBlob);
            stream.getTracks().forEach(track => track.stop());
        };

        mediaRecorder.start();
        recordBtn.disabled = true;
        stopBtn.disabled = false;
        recordingIndicator.classList.remove('hidden');

        const maxSeconds = isDemo ? 120 : 300;
        recordingTimeout = setTimeout(() => {
            if (mediaRecorder && mediaRecorder.state === 'recording') {
                showError(`Maximale Aufnahmezeit (${maxSeconds}s) erreicht. Aufnahme wird gestoppt.`);
                mediaRecorder.stop();
                recordBtn.disabled = false;
                stopBtn.disabled = true;
                recordingIndicator.classList.add('hidden');
            }
        }, maxSeconds * 1000);

    } catch (error) {
        showError('Fehler beim Zugriff auf Mikrofon: ' + error.message);
    }
});

stopBtn.addEventListener('click', () => {
    if (mediaRecorder && mediaRecorder.state === 'recording') {
        if (recordingTimeout) {
            clearTimeout(recordingTimeout);
            recordingTimeout = null;
        }
        mediaRecorder.stop();
        recordBtn.disabled = false;
        stopBtn.disabled = true;
        recordingIndicator.classList.add('hidden');
    }
});

async function processAudio(blob) {
    showLoading();

    try {
        const formData = new FormData();
        formData.append('audio', blob, 'recording.webm');

        const uploadResponse = await fetch('/api/upload_audio', {
            method: 'POST',
            body: formData
        });

        if (!uploadResponse.ok) {
            throw new Error('Transkription fehlgeschlagen');
        }

        const uploadData = await uploadResponse.json();
        const transcript = uploadData.transcript;

        transcriptArea.value = 'Sie: ' + transcript;

        const replyResponse = await fetch('/api/reply', {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify({
                session_id: sessionId,
                text: transcript,
                mode: modeSelect.value,
                difficulty: currentDifficulty
            })
        });

        if (!replyResponse.ok) {
            const errorData = await replyResponse.json();
            if (errorData.is_demo && errorData.error.includes('Demo beendet')) {
                showError(errorData.error + ' Jetzt auf debatti.ch buchen!');
                recordBtn.disabled = true;
            } else {
                throw new Error(errorData.error || 'Antwort fehlgeschlagen');
            }
            return;
        }

        const replyData = await replyResponse.json();

        responseText.value = replyData.response;
        responseSection.classList.remove('hidden');

        feedbackText.value = replyData.feedback;
        feedbackSection.classList.remove('hidden');

        currentRound = replyData.round;
        currentRoundDisplay.textContent = currentRound;

        if (replyData.demo_finished) {
            localStorage.setItem('debatti_demo_used', 'true');
            recordBtn.disabled = true;
            const stickyCta = document.getElementById('stickyCta');
            if (stickyCta) {
                stickyCta.style.display = 'block';
            }
            showDemoModal();
        } else if (currentRound >= 10) {
            recordBtn.disabled = true;
            showError('Session-Limit erreicht. Sie haben 10 Runden absolviert.');
        }

        exportBtn.disabled = false;

        const ttsResponse = await fetch('/api/tts', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                text: replyData.response
            })
        });

        if (ttsResponse.ok) {
            const audioBlob = await ttsResponse.blob();
            const audioUrl = URL.createObjectURL(audioBlob);
            audioPlayer.src = audioUrl;
        }

    } catch (error) {
        showError(error.message);
    } finally {
        hideLoading();
    }
}

playAudioBtn.addEventListener('click', () => {
    if (audioPlayer.src) {
        audioPlayer.play();
    }
});

exportBtn.addEventListener('click', async () => {
    if (!sessionId) {
        showError('Keine Session zum Exportieren verfügbar');
        return;
    }

    try {
        const response = await fetch(`/api/export/${sessionId}`);
        if (!response.ok) {
            throw new Error('Export fehlgeschlagen');
        }

        const text = await response.text();
        const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `debatti_session_${sessionId.substring(0, 8)}.txt`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

    } catch (error) {
        showError('Fehler beim Export: ' + error.message);
    }
});

initSession();

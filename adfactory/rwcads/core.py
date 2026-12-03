"""Shared plumbing: config, paths, shell helpers, narration (Kokoro TTS), QR code."""
import os, sys, json, hashlib, subprocess, base64

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.environ.get('RWC_CONFIG', f'{ROOT}/config.json')))
WORK = os.environ.get('RWC_WORK', CFG.get('work_dir', f'{ROOT}/work'))
FPS = 30

def path(*p):
    q = os.path.join(WORK, *p); os.makedirs(os.path.dirname(q), exist_ok=True); return q

def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f'FAILED: {" ".join(map(str, cmd))[:400]}\n{r.stderr[-1500:]}')
    return r.stdout

def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                capture_output=True, text=True).stdout or 0)

def uri(p):
    ext = 'png' if p.endswith('png') else 'jpeg'
    return f'data:image/{ext};base64,' + base64.b64encode(open(p, 'rb').read()).decode()

_K = None
def tts(text, voice=None, speed=None):
    """Narration wav, cached by text+voice+speed."""
    global _K
    voice = voice or CFG['voice']; speed = speed or CFG['voice_speed']
    h = hashlib.md5(f'{voice}|{speed}|{text}'.encode()).hexdigest()[:14]
    wav = path('tts', f'{h}.wav')
    if not os.path.exists(wav):
        import soundfile as sf
        if _K is None:
            from kokoro_onnx import Kokoro
            _K = Kokoro(path('models', 'kokoro-v1.0.onnx'), path('models', 'voices-v1.0.bin'))
        s, sr = _K.create(text, voice=voice, speed=speed, lang='en-us')
        tmp = f'{wav}.{os.getpid()}.part.wav'; sf.write(tmp, s, sr); os.replace(tmp, wav)
    return wav

def qr_png():
    p = path('assets', 'qr.png')
    if not os.path.exists(p):
        import qrcode
        qrcode.make(CFG['facebook_url'], border=1, box_size=12).save(p)
    return p

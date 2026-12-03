"""Spec-driven renderer. A spec is JSON: {id, title, scenes:[...]} with scene kinds
card | anim | freeze | clip | vs | end  (see README). Output: 1080x1350 H.264/AAC mp4."""
import os, re, html, json, hashlib, shutil
import numpy as np, soundfile as sf
from playwright.sync_api import sync_playwright
from .core import CFG, FPS, path, sh, dur, uri, tts, qr_png
from .styles import CARD, OV, W, H, VY, VH, BG, bug
from . import fetch

PRESET = CFG.get('encoder_preset', 'veryfast')
ENC = ['-c:v', 'libx264', '-preset', PRESET, '-crf', '22', '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p', '-r', str(FPS),
       '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2']
SRC_CITY = f'SOURCE: CITY OF {CFG["city"].upper()} MEETING VIDEO · MACHINE CAPTIONS'
_MEET = None

def end_body():
    return (f'<div class="t m">{CFG["brand"].replace(" WINDY", "<br>WINDY")}</div>'
            f'<div class="by" style="color:#fff">{CFG["city"]}\'s public meetings, on the record.</div>'
            f'<div class="qr"><img src="{uri(qr_png())}"><div><div class="l">{CFG["brand"].title()}</div><div class="u">{CFG["facebook_label"]}</div></div></div>')

def frag_path(media_key, start, end):
    return path('frag', hashlib.md5(f'{media_key}|{start:.2f}|{end:.2f}'.encode()).hexdigest()[:12] + '.mp4')

def fragment(media_key, start, end):
    """Cut [start,end] (meeting seconds) from the meeting video into a cached fragment."""
    global _MEET
    _MEET = _MEET or fetch.by_key()
    h = hashlib.md5(f'{media_key}|{start:.2f}|{end:.2f}'.encode()).hexdigest()[:12]
    out = path('frag', f'{h}.mp4')
    if os.path.exists(out): return out
    m = _MEET[media_key]; part = f'{out}.{os.getpid()}.part.mp4'
    cut = lambda src: sh(['ffmpeg', '-y', '-v', 'error', '-ss', f'{start:.2f}', '-t', f'{end-start:.2f}', '-i', src,
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', part])
    src = fetch.local_media(m)
    if src: cut(src)
    else:
        try: cut(fetch.media_url(m))          # ranged read straight from the release: no full download
        except Exception: cut(fetch.ensure_media(m))
    os.replace(part, out); return out

def tokens(text):
    out, hl, pre = [], False, ''
    for part in re.split(r'(<span class="hl">|</span>)', text):
        if part == '<span class="hl">': hl = True; continue
        if part == '</span>': hl = False; continue
        ws = html.unescape(part).split()
        for j, w in enumerate(ws):
            if w in ('"', '(', '[') and j == len(ws) - 1 and not part[-1:].isspace(): pre += w; continue   # opening quote right before a highlight
            if out and not pre and re.fullmatch(r'[,.;:!?"\')\]…]+', w): out[-1] = (out[-1][0] + w, out[-1][1]); continue   # stray punctuation joins the word before
            if out and re.match(r'[,.;:!?…]', w) and not part.startswith(' '): out[-1] = (out[-1][0] + w[0], out[-1][1]); w = w[1:].strip()
            if w: out.append((pre + w, hl)); pre = ''
    return out

class Renderer:
    def __init__(self, spec, outdir):
        self.spec = spec; self.scenes = spec['scenes']
        self.dir = path('build', spec['id']); self.outdir = outdir
        if os.path.isdir(self.dir): shutil.rmtree(self.dir)
        os.makedirs(self.dir)

    # ---------------- pictures
    def page(self, pg, css, body, transparent=False):
        pg.set_content(f'<html><head><style>{css}</style></head><body{" style=background:transparent" if transparent else ""}>{body}</body></html>')

    def caption_track(self, pg, segs, d, out, cls=''):
        """segs: [{t0,text,top,words?}] -> alpha .mov, current word in amber, spoken words white."""
        fr = []
        for i, s in enumerate(segs):
            t1 = segs[i + 1]['t0'] if i + 1 < len(segs) else d
            tk = tokens(s['text'])
            if s.get('words') and len(s['words']) == len(tk):
                times = [max(s['t0'], w[0]) for w in s['words']]
            else:
                span = max(0.4, min(t1 - s['t0'] - 0.25, sum(len(w) + 2 for w, _ in tk) * 0.062))
                wts = [len(w) + 2 for w, _ in tk]; tot = sum(wts) or 1; acc = 0; times = []
                for x in wts: times.append(s['t0'] + span * acc / tot); acc += x
            for j, t in enumerate(times): fr.append((t, i, j))
            fr.append((min(t1 - 0.05, times[-1] + 0.45 if times else s['t0']), i, len(tk)))
        fr.sort(key=lambda x: x[0])
        files = []
        for k, (st, i, j) in enumerate(fr):
            s = segs[i]; tk = tokens(s['text'])
            spans = ''.join(f'<span class="{"d" if q < j else ("c" if q == j else "")}{" h" if h else ""}">{html.escape(w)}</span> ' for q, (w, h) in enumerate(tk))
            self.page(pg, OV, f'<div class="kc {cls}" style="top:{s["top"]}px">{spans}</div>', True)
            p = f'{out}_{k:03d}.png'; pg.screenshot(path=p, omit_background=True); files.append((st, p))
        blank = out + '_blank.png'; self.page(pg, OV, '', True); pg.screenshot(path=blank, omit_background=True)
        with open(out + '.txt', 'w') as f:
            if not files or files[0][0] > 0: f.write(f"file '{blank}'\nduration {files[0][0] if files else d:.3f}\n")
            for k, (st, p) in enumerate(files):
                nxt = files[k + 1][0] if k + 1 < len(files) else d
                f.write(f"file '{p}'\nduration {max(nxt - st, 0.034):.3f}\n")
            f.write(f"file '{files[-1][1] if files else blank}'\n")
        sh(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', out + '.txt', '-vf', f'fps={FPS}',
            '-c:v', 'qtrle', '-pix_fmt', 'argb', '-t', f'{d:.3f}', out + '.mov'])

    def prep(self):
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(viewport={'width': W, 'height': H})
            for i, s in enumerate(self.scenes):
                s['_id'] = f'{i:02d}'; base = f'{self.dir}/{s["_id"]}'; k = s['kind']
                if k == 'end':
                    s.update(kind='card', body=end_body(), vo=s.get('vo') or f'{CFG["brand"].title()}. Watch the full meeting. Then decide.',
                             src=s.get('src', 'PRODUCED BY THE REAL WINDY CITY. MEETING QUOTES ARE CITY VIDEO WITH MACHINE CAPTIONS; [BRACKETS] = UNCLEAR ON THE RECORDING.'),
                             still=True, hit=False, tail=2.2); k = 'card'
                if k in ('card', 'anim'):
                    s['_wav'] = tts(s['vo']); s['_d'] = dur(s['_wav']) + s.get('tail', 0.8) + 0.35
                    src = f'<div class="src">{s["src"]}</div>' if s.get('src') else ''
                    body = f'<div class="card">{s["body"]}</div>{bug()}{src}'
                    if k == 'card':
                        self.page(pg, CARD, body); pg.wait_for_timeout(150); pg.screenshot(path=base + '.png')
                    else:
                        self.page(pg, CARD, body + f'<script>window.seek=function(t){{{s.get("js","")}}}</script>'); pg.wait_for_timeout(150)
                        fd = base + '_fr'; os.makedirs(fd, exist_ok=True); afps = CFG.get('anim_fps', 30)
                        for n in range(int(s['_d'] * afps) + 1):
                            pg.evaluate('(t)=>{document.getAnimations().forEach(a=>{a.pause();a.currentTime=t*1000});window.seek(t)}', n / afps)
                            pg.screenshot(path=f'{fd}/{n:05d}.jpg', type='jpeg', quality=90)
                elif k == 'freeze':
                    s['_wav'] = tts(s['vo']); s['_d'] = dur(s['_wav']) + s.get('tail', 0.8) + 0.35
                    self.page(pg, CARD, f'{bug()}<div style="position:absolute;left:0;right:0;bottom:0;height:640px;background:linear-gradient(transparent,rgba(5,8,17,.96) 38%)"></div>'
                                        f'<div style="position:absolute;left:84px;right:84px;bottom:110px">{s["body"]}</div>', True)
                    pg.wait_for_timeout(150); pg.screenshot(path=base + '_ov.png', omit_background=True)
                elif k == 'clip':
                    s['_frag'] = fragment(s['media'], s['start'], s['end']); d = s['end'] - s['start']
                    self.page(pg, OV, f'{bug()}<div class="top"><div class="tag">{s["tag"]}</div></div>'
                                      f'<div class="np"><div class="n">{html.escape(s["name"])}</div><div class="d">{html.escape(s["date"])}</div></div>'
                                      f'<div class="src">{s.get("src", SRC_CITY)}</div>', True)
                    pg.wait_for_timeout(80); pg.screenshot(path=base + '_ov.png', omit_background=True)
                    self.caption_track(pg, [dict(g, top=VY + VH + 80) for g in s['segs']], d, base + '_kc')
                elif k == 'vs':
                    T, B = s['top'], s['bot']
                    T['_frag'] = fragment(T['media'], T['start'], T['end']); B['_frag'] = fragment(B['media'], B['start'], B['end'])
                    d1, d2 = T['end'] - T['start'], B['end'] - B['start']
                    lab = lambda y, x: f'<div class="vsl" style="top:{y}px">{html.escape(x["label"])}</div><div class="vsd" style="top:{y+44}px">{html.escape(x["date"])}</div>'
                    self.page(pg, OV, f'{bug()}<div class="head">{s["head"]}</div>{lab(190, T)}{lab(760, B)}'
                                      f'<div class="vsx" style="top:698px">VS</div><div class="src">{s.get("src", SRC_CITY)}</div>', True)
                    pg.wait_for_timeout(80); pg.screenshot(path=base + '_ov.png', omit_background=True)
                    segs = [dict(g, top=556) for g in T['segs']] + [dict(g, t0=g['t0'] + d1, top=1126,
                            words=[[w[0] + d1] + list(w[1:]) for w in g.get('words') or []] or None) for g in B['segs']]
                    self.caption_track(pg, segs, d1 + d2, base + '_kc', 'v')
            b.close()

    # ---------------- video
    def scene(self, s):
        base = f'{self.dir}/{s["_id"]}'; out, tmp = base + '.mp4', base + '.part.mp4'; k = s['kind']
        vo_af = lambda d: f'[1:a]aresample=48000,aformat=channel_layouts=stereo,adelay=350|350,apad,atrim=0:{d:.3f},volume=1.7[a]'
        if k == 'card':
            d = s['_d']; z = "1" if s.get('still') else "if(lt(on,8),1.07-0.00875*on,1+0.00012*(on-8))"
            vf = (f'[0:v]format=yuv420p,loop=-1:1,trim=duration={d:.3f},setpts=PTS-STARTPTS,'
                  f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},"
                  f"noise=alls=7,eq=brightness=0.35:enable='lt(t,0.05)',fade=t=out:st={d-0.2:.3f}:d=0.2[v]")
            sh(['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS), '-i', base + '.png', '-i', s['_wav'], '-filter_complex', vf + ';' + vo_af(d),
                '-map', '[v]', '-map', '[a]', '-t', f'{d:.3f}', *ENC, tmp])
        elif k == 'anim':
            d = s['_d']; afps = CFG.get('anim_fps', 30)
            vf = f"[0:v]fps={FPS},format=yuv420p,noise=alls=5,fade=t=out:st={d-0.2:.3f}:d=0.2[v]"
            sh(['ffmpeg', '-y', '-v', 'error', '-framerate', str(afps), '-i', f'{base}_fr/%05d.jpg', '-i', s['_wav'], '-filter_complex', vf + ';' + vo_af(d),
                '-map', '[v]', '-map', '[a]', '-t', f'{d:.3f}', *ENC, tmp])
        elif k == 'freeze':
            d = s['_d']; still = base + '_still.png'
            sh(['ffmpeg', '-y', '-v', 'error', '-ss', f'{s["t"] - s["start"]:.2f}', '-i', fragment(s['media'], s['start'], s['end']), '-frames:v', '1', still])
            from PIL import Image
            iw0, ih0 = Image.open(still).size; iw = round(iw0 * H * 2 / ih0)
            cx = int(min(iw - W * 2, max(0, iw * s.get('fx', 0.5) - W)))
            vf = (f'[0:v]loop=-1:1,trim=duration={d:.3f},setpts=PTS-STARTPTS,scale=-2:{H*2},crop={W*2}:{H*2}:{cx}:0,hue=s=0,eq=contrast=1.25:brightness=-0.04,'
                  f"zoompan=z='1+0.0009*on':x='iw/2-(iw/zoom/2)':y='ih*0.42-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},noise=alls=12,format=yuv420p[bg];"
                  f'[2:v]format=rgba,fade=t=in:st=0.3:d=0.35:alpha=1[ov];[bg][ov]overlay=0:0,fade=t=in:st=0:d=0.25,fade=t=out:st={d-0.2:.3f}:d=0.2[v]')
            sh(['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS), '-i', still, '-i', s['_wav'], '-loop', '1', '-framerate', str(FPS), '-t', f'{d:.3f}',
                '-i', base + '_ov.png', '-filter_complex', vf + ';' + vo_af(d), '-map', '[v]', '-map', '[a]', '-t', f'{d:.3f}', *ENC, tmp])
        elif k == 'clip':
            d = s['end'] - s['start']
            g = 'hue=s=0,eq=contrast=1.2:brightness=-0.03,noise=alls=8:allf=t,' if s.get('bw') else 'eq=saturation=1.05,'
            vf = (f'[0:v]setpts=PTS-STARTPTS,fps={FPS},split[x][y];'
                  f'[x]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=28:3,eq=brightness=-0.32:saturation=0.4[bgv];'
                  f'[y]scale={W}:{VH},{g}format=yuv420p[fg];[bgv][fg]overlay=0:{VY}[b0];[1:v]format=rgba[ov];[b0][ov]overlay=0:0[b1];'
                  f"[2:v]format=rgba[kc];[b1][kc]overlay=0:0{self.timer(s)},format=yuv420p,eq=brightness=0.3:enable='lt(t,0.04)',fade=t=out:st={d-0.12:.3f}:d=0.12[v];"
                  f'[0:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-15:TP=-1.5:LRA=9,'
                  f'afade=t=in:st=0:d=0.08,afade=t=out:st={d-0.2:.3f}:d=0.2[a]')
            sh(['ffmpeg', '-y', '-v', 'error', '-i', s['_frag'], '-loop', '1', '-framerate', str(FPS), '-t', f'{d:.3f}', '-i', base + '_ov.png',
                '-i', base + '_kc.mov', '-filter_complex', vf, '-map', '[v]', '-map', '[a]', '-t', f'{d:.3f}', *ENC, tmp])
        elif k == 'vs':
            T, B = s['top'], s['bot']; d1, d2 = T['end'] - T['start'], B['end'] - B['start']; d = d1 + d2; vh = 540
            g = lambda x: 'hue=s=0,eq=contrast=1.2,noise=alls=12:allf=t,' if x.get('bw') else ''
            vf = (f'[0:v]setpts=PTS-STARTPTS,fps={FPS},scale={W}:{vh}:force_original_aspect_ratio=increase,crop={W}:{vh},{g(T)}'
                  f"tpad=stop_mode=clone:stop_duration={d2:.3f},eq=brightness=-0.22:saturation=0.5:enable='gte(t,{d1})',format=yuv420p[t];"
                  f'[1:v]setpts=PTS-STARTPTS,fps={FPS},scale={W}:{vh}:force_original_aspect_ratio=increase,crop={W}:{vh},{g(B)}'
                  f"tpad=start_mode=clone:start_duration={d1:.3f},eq=brightness=-0.22:saturation=0.5:enable='lt(t,{d1})',format=yuv420p[b];"
                  f'color=c=0x050811:s={W}x{H}:r={FPS}:d={d:.3f}[bg];[bg][t]overlay=0:180[x1];[x1][b]overlay=0:750[x2];'
                  f'[2:v]format=rgba[ov];[x2][ov]overlay=0:0[x3];[3:v]format=rgba[kc];[x3][kc]overlay=0:0,format=yuv420p,'
                  f"eq=brightness=0.3:enable='lt(t,0.04)+between(t,{d1},{d1+0.04})',fade=t=out:st={d-0.12:.3f}:d=0.12[v];"
                  f'[0:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-15:TP=-1.5:LRA=9,atrim=0:{d1:.3f},afade=t=out:st={d1-0.15:.3f}:d=0.15[a1];'
                  f'[1:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-15:TP=-1.5:LRA=9,atrim=0:{d2:.3f},afade=t=out:st={d2-0.2:.3f}:d=0.2[a2];'
                  f'[a1][a2]concat=n=2:v=0:a=1[a]')
            sh(['ffmpeg', '-y', '-v', 'error', '-i', T['_frag'], '-i', B['_frag'], '-loop', '1', '-framerate', str(FPS), '-t', f'{d:.3f}',
                '-i', base + '_ov.png', '-i', base + '_kc.mov', '-filter_complex', vf, '-map', '[v]', '-map', '[a]', '-t', f'{d:.3f}', *ENC, tmp])
        os.replace(tmp, out); s['_dur'] = dur(out); return out

    def timer(self, s):
        """Running clock burned into a clip: s['timer'] = {'from': seconds already elapsed at clip start, 'label': 'SINCE ITEM CALLED'}."""
        tm = s.get('timer')
        if not tm: return ''
        import subprocess
        font = subprocess.run(['fc-match', '-f', '%{file}', 'Anton'], capture_output=True, text=True).stdout.strip()
        mono = subprocess.run(['fc-match', '-f', '%{file}', 'DejaVu Sans Mono:bold'], capture_output=True, text=True).stdout.strip()
        off = float(tm.get('from', 0)); lab = tm.get('label', 'SINCE THE ITEM WAS CALLED').replace(':', '\\:').replace("'", '')
        x, y = W - 330, VY + 22
        clock = f"%{{eif\\:trunc((t+{off})/60)\\:d}}\\:%{{eif\\:mod(trunc(t+{off})\\,60)\\:d\\:2}}"
        return (f",drawbox=x={x-18}:y={y-10}:w=320:h=128:color=0xe11d2a@0.92:t=fill"
                f",drawtext=fontfile='{mono}':text='{lab}':x={x}:y={y}:fontsize=17:fontcolor=white"
                f",drawtext=fontfile='{font}':text='{clock}':x={x}:y={y+24}:fontsize=80:fontcolor=white")

    def score(self, total):
        sr = 48000; n = int(total * sr); t = np.arange(n) / sr
        seed = int(hashlib.md5(self.spec['id'].encode()).hexdigest()[:6], 16); rng = np.random.default_rng(seed)
        root = [55, 49, 58.27, 51.91][seed % 4]
        drone = (np.sin(2*np.pi*root*t) + 0.6*np.sin(2*np.pi*root*1.4983*t + 1) + 0.35*np.sin(2*np.pi*root*2.006*t)) * (0.75 + 0.25*np.sin(2*np.pi*0.25*t))
        nz = np.convolve(rng.standard_normal(n), np.ones(220)/220, 'same') * 3
        bpm = [60, 72, 84][seed % 3] / 60
        pulse = np.sin(2*np.pi*48*t) * np.exp(-(((t * bpm) % 1.0) * 9)) * 0.9
        y = 0.55*drone + 0.25*nz + pulse
        gain = np.full(n, 0.06); fx = np.zeros(n); pos = 0.0
        for s in self.scenes:
            a, b = pos, pos + s['_dur']; i0, i1 = int(a*sr), min(int(b*sr), n)
            if s['kind'] in ('clip', 'vs'): gain[i0:i1] = 0.018
            if s.get('hit', s['kind'] in ('card', 'anim', 'freeze')) and i0 < n:
                m = min(int(1.6*sr), n - i0); tt = np.arange(m)/sr; f = 70*np.exp(-tt*2.2) + 32
                fx[i0:i0+m] += np.sin(2*np.pi*np.cumsum(f)/sr) * np.exp(-tt*2.6) * 0.75 + rng.standard_normal(m)*np.exp(-tt*28)*0.25
            if s.get('tick'):
                for kk in np.arange(a + 0.2, b - 0.2, 1.0):
                    j = int(kk*sr); m = int(0.03*sr)
                    fx[j:j+m] += np.sin(2*np.pi*2400*np.arange(m)/sr) * np.exp(-np.arange(m)/sr*160) * 0.35
            pos = b
        kk = int(sr*0.25); gain = np.convolve(gain, np.ones(kk)/kk, 'same')
        y = (y*gain + fx*0.55).astype(np.float32)
        p = f'{self.dir}/score.wav'; sf.write(p, np.stack([y, y], 1), sr); return p

    def render(self):
        out = os.path.join(self.outdir, f'{self.spec["id"]}.mp4')
        self.prep(); files = [self.scene(s) for s in self.scenes]
        with open(f'{self.dir}/list.txt', 'w') as f: f.writelines(f"file '{p}'\n" for p in files)
        cat = f'{self.dir}/cat.mp4'
        sh(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', f'{self.dir}/list.txt', '-c', 'copy', cat])
        sc = self.score(dur(cat))
        sh(['ffmpeg', '-y', '-v', 'error', '-i', cat, '-i', sc, '-filter_complex',
            '[0:a][1:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.2:LRA=9[a]',
            '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', out + '.part.mp4'])
        os.replace(out + '.part.mp4', out)
        shutil.rmtree(self.dir, ignore_errors=True)
        return out, dur(out)

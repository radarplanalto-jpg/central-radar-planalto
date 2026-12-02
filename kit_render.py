# kit_render.py — kit de produção dos vídeos do Radar Planalto (Shorts 1080x1920), v3 (02/12/2026)
# Usa-se no workbench do Composio (tem run_composio_tool). Rodar em NAMESPACE ISOLADO para não colidir nomes:
#   NS={'run_composio_tool':run_composio_tool,'__name__':'kit'}; exec(open('/tmp/w/kit.py').read(),NS)
import os, re, json, subprocess, urllib.request
os.makedirs('/tmp/w', exist_ok=True)
try:
    import imageio_ffmpeg
except ImportError:
    subprocess.run(['pip', 'install', '-q', 'imageio-ffmpeg']); import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont
FF = imageio_ffmpeg.get_ffmpeg_exe(); W, H = 1080, 1920; VOICE = 'onwK4e9ZLuTAKqWW03F9'  # Daniel: NUNCA mudar
TH = {'POL': dict(nome='POLÍTICA', bg=(12,14,20), card=(20,24,34), acc=(255,176,32), txt=(245,247,250), sub=(160,170,185), j='Política sem torcida.'),
      'ECO': dict(nome='ECONOMIA', bg=(5,34,46), card=(9,52,68), acc=(0,205,225), txt=(240,250,252), sub=(150,190,200), j='Economia sem economês.'),
      'AGRO': dict(nome='AGRO', bg=(244,238,220), card=(252,249,238), acc=(46,125,50), txt=(28,46,28), sub=(90,110,80), j='@radarplanalto'),
      'FIN': dict(nome='FINANÇAS', bg=(10,14,20), card=(17,24,38), acc=(57,255,136), txt=(245,247,250), sub=(160,170,185), j='Dinheiro sem enrolação.'),
      'NEG': dict(nome='NEGÓCIOS DIGITAIS', bg=(22,10,40), card=(36,18,64), acc=(255,107,107), txt=(247,242,255), sub=(185,170,210), j='Negócio digital sem promessa fácil.')}
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def F(s): return ImageFont.truetype(FB, int(s))
EMO = re.compile('[\U00010000-\U0010ffff\u2190-\u21ff\u2600-\u27bf\ufe0f]')
def clean(s):
    s = s.replace('→', '§'); s = EMO.sub('', s).replace('§', '→'); s = s.replace('"', '').replace('“', '').replace('”', '')
    return re.sub(r'\(.*?\)\s*$', '', s.split('|')[0]).strip(' ·').strip()
def dur(p):
    d = subprocess.run([FF, '-i', p], capture_output=True, text=True).stderr; m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', d); return int(m[1])*3600 + int(m[2])*60 + float(m[3])
def run(c):
    r = subprocess.run(c, capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[-800:])
HD = re.compile(r'^\[\d+\s*[–-]\s*\d+s\]\s*(.+?)(?:\s+—\s+(.*))?$')
def parse(txt):
    sc = []; cur = None
    def tela(s):
        m = re.findall(r'[“"]([^”"]+)[”"]', s.split('|')[0]); return clean(' · '.join(m)) if m else clean(s)
    def feed(ln):
        nonlocal cur
        ln = ln.strip()
        if not ln or ln.startswith(('Imagem', 'Trecho', '[APOIO', 'Selos', 'APOIO')): return
        m = re.match(r'^(?:SELO )?LADO ([AB])\s*[—-]\s*(.*)$', ln)
        if m:
            cur = dict(label='', side='LADO ' + m[1], tela='LADO ' + m[1], narr=[]); sc.append(cur); ln = m[2].strip()
            if not ln: return
        if cur is None: return
        m = re.match(r'^NARRAÇÃO:\s*(.*)$', ln)
        if m: cur['narr'].append(m[1].strip()); return
        m = re.match(r'^(?:TELA|Tela):\s*(.*)$', ln)
        if m:
            t = tela(m[1])
            if t and (not cur['side'] or cur['tela'].startswith('LADO')): cur['tela'] = t
            return
        m = re.match(r'^[“"](.+)[”"]$', ln)
        if m: cur['narr'].append(m[1].strip())
    for raw in txt.split('\n'):
        ln = raw.strip(); m = HD.match(ln)
        if m:
            cur = dict(label=m[1].strip(), side='', tela='', narr=[]); sc.append(cur)
            t = re.search(r'Tela:\s*(.*)$', m[2] or '')
            if t: cur['tela'] = tela(t[1])
        else: feed(raw)
    return [dict(label=c['label'], side=c['side'], tela=c['tela'], narr=' '.join(c['narr'])) for c in sc if c['narr']]
def tts(t, o):
    r, e = run_composio_tool('ELEVENLABS_TEXT_TO_SPEECH', {'voice_id': VOICE, 'text': t, 'model_id': 'eleven_multilingual_v2', 'output_format': 'mp3_44100_128',
        'voice_settings': {'stability': 0.45, 'similarity_boost': 0.8, 'style': 0.25, 'use_speaker_boost': True}})
    if e or not r or not r.get('data'): raise RuntimeError('TTS ' + str(e))
    urllib.request.urlretrieve(r['data']['file']['s3url'], o)
def wrap(d, t, f, mw):
    o = []; c = ''
    for w in t.split():
        x = (c + ' ' + w).strip()
        if d.textlength(x, font=f) <= mw: c = x
        else: o.append(c); c = w
    return o + ([c] if c else [])
def fit(d, text, mw, mh, start, lo=40, lh=1.12):
    sz = start
    while True:
        ft = F(sz); L = wrap(d, text, ft, mw)
        if len(L) * sz * lh <= mh or sz <= lo: return ft, L, sz
        sz -= 4
def block(d, text, box, fill, start=150, stroke=0, sf=(0,0,0), lo=40, center=True):
    x0, y0, x1, y1 = box; ft, L, sz = fit(d, text, x1 - x0, y1 - y0, start, lo); y = y0 + ((y1 - y0) - len(L) * sz * 1.12) / 2
    for ln in L:
        x = (x0 + x1) / 2 if center else x0
        d.text((x, y), ln, font=ft, fill=fill, stroke_width=stroke, stroke_fill=sf, anchor='ma' if center else 'la'); y += sz * 1.12
def prog(d, y, p, trk, acc): d.rounded_rectangle([90, y, 990, y + 12], radius=6, fill=trk); d.rounded_rectangle([90, y, 90 + int(900 * p), y + 12], radius=6, fill=acc)
def header(d, T, txt, acc, y=70):
    d.text((50, y), 'RADAR PLANALTO', font=F(46), fill=txt)
    f = F(36); tw = d.textlength(T['nome'], font=f); x0 = 1030 - tw - 50
    d.rounded_rectangle([x0, y - 8, 1030, y + 58], radius=33, outline=acc, width=4); d.text((x0 + 25, y + 4), T['nome'], font=f, fill=acc)
def frame(s, cap, p, design):
    T = TH[s['tema']]; tag = s['side'] or s['label']; tela = s['tela'] or s['label']; isf = tela.upper().startswith('FONTE'); n = '%02d/%02d' % (s['n'], s['total'])
    im = Image.new('RGB', (W, H), T['bg']); d = ImageDraw.Draw(im); capfill = (255, 255, 255); capstroke = (0, 0, 0); jfill = T['acc'] if sum(T['bg']) < 450 else T['txt']
    if design == 'B' and s['tema'] == 'ECO':
        d.rectangle([0, 0, W, 14], fill=T['acc']); header(d, T, T['txt'], T['acc']); d.text((50, 200), ('%s  %s' % (n, tag)).upper(), font=F(40), fill=T['sub'])
        block(d, tela.upper() if not isf else tela, (70, 300, 1010, 1120), T['sub'] if isf else T['acc'], 56 if isf else 170, 0 if isf else 5, (0, 60, 80)); prog(d, 1190, p, T['card'], T['acc'])
    elif design == 'B' and s['tema'] == 'POL':
        d.rectangle([0, 0, W, 14], fill=(255, 60, 60)); header(d, T, T['txt'], (255, 60, 60))
        d.rectangle([0, 180, W, 250], fill=(220, 30, 40)); d.text((50, 192), '● RADAR URGENTE', font=F(44), fill=(255, 255, 255)); d.text((1030, 196), n, font=F(36), fill=(255, 255, 255), anchor='ra')
        if isf: block(d, tela, (70, 330, 1010, 1000), T['sub'], 56)
        else:
            txt = tela.upper() if not tela.startswith('LADO') else (tag + ' · ' + 'RADAR').upper()
            ft, L, sz = fit(d, txt, 940, 700, 130, 56); words = max(txt.split(), key=len); y = 330 + (700 - len(L) * sz * 1.12) / 2
            for ln in L:
                x = 70
                for w in ln.split():
                    d.text((x, y), w, font=ft, fill=(255, 214, 0) if w == words else (255, 255, 255)); x += d.textlength(w + ' ', font=ft)
                y += sz * 1.12
        if s['side']:
            c = (30, 90, 200) if s['side'] == 'LADO A' else (200, 60, 40); d.rectangle([0, 1050, W, 1160], fill=c); d.text((540, 1070), s['side'], font=F(64), fill=(255, 255, 255), anchor='ma')
        prog(d, 1200, p, (30, 34, 46), (255, 214, 0)); jfill = (255, 214, 0)
    elif design == 'B' and s['tema'] == 'AGRO':
        bg = (18, 48, 26); d.rectangle([0, 0, W, H], fill=bg)
        for i in range(12): d.polygon([(0, 200 + i * 130), (W, 150 + i * 130), (W, 175 + i * 130), (0, 225 + i * 130)], fill=(24, 62, 34))
        d.rectangle([0, 0, W, 14], fill=(255, 200, 40)); header(d, T, (255, 255, 255), (255, 200, 40))
        d.rounded_rectangle([60, 220, 1020, 1140], radius=40, fill=(255, 200, 40)); d.text((100, 250), (n + '  ' + tag).strip().upper(), font=F(40), fill=(18, 48, 26))
        block(d, tela.upper() if not isf else tela, (100, 330, 980, 1090), (18, 48, 26), 56 if isf else 170); prog(d, 1190, p, (30, 70, 40), (255, 200, 40)); jfill = (255, 200, 40)
    elif design == 'B' and s['tema'] == 'FIN':
        d.rectangle([0, 0, W, H], fill=(6, 24, 16)); d.rectangle([0, 0, W, 14], fill=(255, 200, 40)); header(d, T, (255, 255, 255), (255, 200, 40))
        d.text((50, 200), (n + '  ' + tag).upper(), font=F(40), fill=(190, 220, 200))
        parts = [x.strip() for x in tela.split(' · ') if x.strip()][:3] if not isf else []
        if isf or not parts: block(d, tela, (70, 300, 1010, 1100), (190, 220, 200), 56)
        elif len(parts) == 2:
            for i, t in enumerate(parts):
                x0 = 60 if i == 0 else 560; d.rounded_rectangle([x0, 280, x0 + 460, 1100], radius=30, fill=(20, 60, 40) if i == 0 else (255, 200, 40))
                block(d, t.upper(), (x0 + 20, 300, x0 + 440, 1080), (57, 255, 136) if i == 0 else (6, 24, 16), 120, 0, (0, 0, 0), 36)
            d.ellipse([480, 640, 600, 740], fill=(255, 255, 255), outline=(0, 0, 0), width=4); d.text((540, 668), 'VS', font=F(52), fill=(6, 24, 16), anchor='ma')
        else:
            h = (820 - 30 * (len(parts) - 1)) / len(parts)
            for i, t in enumerate(parts):
                y0 = 280 + i * (h + 30); d.rounded_rectangle([60, y0, 1020, y0 + h], radius=28, fill=(20, 60, 40) if i % 2 == 0 else (255, 200, 40))
                block(d, t.upper(), (90, y0 + 10, 990, y0 + h - 10), (57, 255, 136) if i % 2 == 0 else (6, 24, 16), 100, 0, (0, 0, 0), 36)
        prog(d, 1190, p, (20, 50, 36), (255, 200, 40)); jfill = (255, 200, 40)
    elif design == 'B' and s['tema'] == 'NEG':
        Y = (255, 214, 0); K = (20, 10, 30); d.rectangle([0, 0, W, H], fill=Y)
        for i in range(-2, 22): d.polygon([(i * 60, 0), (i * 60 + 30, 0), (i * 60 - 90, 70), (i * 60 - 120, 70)], fill=K)
        d.rectangle([0, 70, W, 150], fill=K); d.text((50, 88), 'RADAR PLANALTO', font=F(44), fill=Y); d.text((1030, 94), 'NEGÓCIOS DIGITAIS', font=F(34), fill=(255, 107, 107), anchor='ra')
        d.text((50, 190), (n + '  ' + tag).upper(), font=F(40), fill=K)
        block(d, tela.upper() if not isf else tela, (70, 280, 1010, 1100), K if not isf else (90, 70, 20), 56 if isf else 150); prog(d, 1190, p, (230, 190, 0), K); jfill = K
    else:  # design A (e fallback)
        d.rectangle([0, 0, W, 14], fill=T['acc']); header(d, T, T['txt'], T['acc'])
        d.rounded_rectangle([50, 230, 1030, 1260], radius=28, fill=T['card'], outline=T['acc'], width=6); d.text((90, 270), n, font=F(86), fill=T['acc'])
        if tag:
            f = F(36); tw = d.textlength(tag, font=f); d.rounded_rectangle([990 - tw - 50, 285, 990, 345], radius=14, fill=T['acc']); d.text((990 - tw - 25, 293), tag, font=f, fill=T['bg'])
        y = 420; ft = F(44 if isf else 64)
        for ln in wrap(d, tela, ft, 900)[:6]: d.text((90, y), ln, font=ft, fill=T['sub'] if isf else T['txt']); y += 60 if isf else 82
        prog(d, 1190, p, T['bg'], T['acc'])
    ft = F(58); L = wrap(d, cap, ft, 960); y = 1340 + (3 - min(len(L), 3)) * 38
    for ln in L[:4]: d.text(((W - d.textlength(ln, font=ft)) / 2, y), ln, font=ft, fill=capfill, stroke_width=7, stroke_fill=capstroke); y += 80
    d.text((50, 1830), T['j'], font=F(44), fill=jfill)
    return im
def chunks(t, n=6):
    o = []; c = []
    for x in t.split():
        c.append(x)
        if len(c) >= n or x[-1] in '.?!': o.append(' '.join(c)); c = []
    if c: o.append(' '.join(c))
    return o
def prep(key, roteiro, tema, design):
    from concurrent.futures import ThreadPoolExecutor
    sc = parse(roteiro); os.makedirs('/tmp/w/' + key, exist_ok=True)
    for i, s in enumerate(sc): s.update(tema=tema, n=i + 1, total=len(sc), design=design, mp3='/tmp/w/%s/n%d.mp3' % (key, i + 1), key=key)
    with ThreadPoolExecutor(4) as ex: list(ex.map(lambda s: tts(s['narr'], s['mp3']), sc))
    for s in sc: s['dur'] = dur(s['mp3'])
    json.dump(sc, open('/tmp/w/%s/plan.json' % key, 'w'), ensure_ascii=False); return sc
def scene(key, i):
    s = json.load(open('/tmp/w/%s/plan.json' % key))[i]; ch = chunks(s['narr']); tot = sum(len(c) for c in ch); nm = '/tmp/w/%s/s%d' % (key, i + 1); L = []; a = 0.0
    for k, c in enumerate(ch):
        dd = s['dur'] * len(c) / tot; p = '%s_%d.png' % (nm, k); frame(s, c, (a + dd / 2) / s['dur'], s['design']).save(p); L.append((p, dd)); a += dd
    with open(nm + '.txt', 'w') as fh:
        for p, dd in L: fh.write("file '%s'\nduration %.3f\n" % (p, dd))
        fh.write("file '%s'\n" % L[-1][0])
    run([FF, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', nm + '.txt', '-i', s['mp3'], '-vf', 'fps=12,format=yuv420p', '-af', 'loudnorm=I=-22:TP=-2:LRA=11,aresample=44100',
         '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '26', '-threads', '2', '-c:a', 'aac', '-b:a', '128k', '-ac', '2', '-shortest', nm + '.mp4'])
    for p, _ in L: os.remove(p)
def ok(key):
    sc = json.load(open('/tmp/w/%s/plan.json' % key)); bad = []
    for i, s in enumerate(sc):
        p = '/tmp/w/%s/s%d.mp4' % (key, i + 1)
        try: good = os.path.exists(p) and abs(dur(p) - s['dur']) < 0.6
        except Exception: good = False
        if not good: bad.append(i)
    return bad
def render_all(key, budget=150):
    import time; t = time.time()
    for _ in range(4):
        for i in ok(key):
            if time.time() - t > budget: return ok(key)
            try: scene(key, i)
            except Exception: pass
    return ok(key)
def fin(key, nome):
    sc = json.load(open('/tmp/w/%s/plan.json' % key)); open('/tmp/w/%s/all.txt' % key, 'w').write(''.join("file '/tmp/w/%s/s%d.mp4'\n" % (key, i + 1) for i in range(len(sc))))
    out = '/tmp/w/%s.mp4' % nome; run([FF, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', '/tmp/w/%s/all.txt' % key, '-c', 'copy', out])
    return out, round(dur(out), 1), [dict(n=s['n'], label=s['label'], side=s['side'], tela=s['tela'], dur=round(s['dur'], 1)) for s in sc]

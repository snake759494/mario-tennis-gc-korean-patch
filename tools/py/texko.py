"""이미지 글자 한글화: 원본 텍스처의 글자 영역/색/테두리를 측정해 한글을 다시 그린다.
usage: python texko.py render   -> work/texko/<idx>.png + work/texko_cmp_XX.png
       python texko.py build    -> work/build/files/<path> (LZ02 재압축)
"""
import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import gxtex, lz02

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
W = ROOT + '/work'
F_BIG = ROOT + '/NanumSquareNeo-eHv.ttf'
F_PIX = ROOT + '/work/fonts/Galmuri11-Bold.ttf'
SS = 4


def load_map():
    m = {}
    for l in open(W + '/text/tex_ko.txt', encoding='utf-8'):
        l = l.rstrip('\n')
        if '=' in l:
            k, v = l.split('=', 1); m[int(k)] = v
    return m


def measure(a):
    """a: HxWx4 uint8 original"""
    al = a[..., 3] > 100
    ys, xs = np.nonzero(al)
    bb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    yel = al & (r > 150) & (g > 150) & (b < 150) & (r - b > 70)
    wht = al & (r > 190) & (g > 190) & (b > 190)
    blu = al & (b > 120) & (r < 90) & (g < 110)
    med = lambda m, d: tuple(int(np.median(a[..., i][m])) for i in range(3)) if m.sum() > 3 else d
    st = dict(bb=bb, yellow=med(yel, (255, 255, 0)), white=med(wht, (255, 255, 255)),
              blue=med(blu, (24, 24, 200)))
    # columns that are white-filled vs yellow-filled
    cw = wht.sum(0); cy = yel.sum(0)
    st['white_cols'] = cw > cy
    st['has_yellow'] = yel.sum() > 5
    st['has_white'] = wht.sum() > 5
    st['opaque_bg'] = (a[..., 3] > 250).all()
    st['bg'] = tuple(int(v) for v in a[0, 0, :3])
    return st


def white_mask_for(text, st):
    """which chars get white style"""
    n = len(text)
    if not st['has_yellow']:
        return [True] * n
    if not st['has_white']:
        return [False] * n
    m = [False] * n
    first = True
    for i, c in enumerate(text):
        if c == ' ' or c == ':':
            if c == ':': first = True
            continue
        if first:
            m[i] = True; first = False
    return m


def render_line(text, wmask, st, px_h):
    """render at supersampled scale; returns RGBA image (tight ink bbox)"""
    tiny = px_h < 13
    ss = 1 if tiny else SS
    fs = int(px_h * ss * (1.0 if tiny else 1.08))
    font = ImageFont.truetype(F_PIX if tiny else F_BIG, max(fs, 8))
    sw = max(1, int(round(px_h * ss * (0.06 if tiny else 0.075))))
    sh = max(1, int(round(px_h * ss * 0.05)))
    # layout
    xs = []; x = 0
    for c in text:
        xs.append(x); x += font.getlength(c)
    tw = int(x) + 4 * sw + sh + 8; th = int(fs * 1.6) + 4 * sw
    base = (2 * sw + 4, int(fs * 0.25) + 2 * sw)
    lay_sh = Image.new('L', (tw, th)); lay_out = Image.new('L', (tw, th))
    lay_blu = Image.new('L', (tw, th)); lay_fy = Image.new('L', (tw, th)); lay_fw = Image.new('L', (tw, th))
    for c, x0, wm in zip(text, xs, wmask):
        p = (base[0] + x0, base[1])
        ImageDraw.Draw(lay_sh).text((p[0] + sh, p[1] + sh), c, font=font, fill=255, stroke_width=sw, stroke_fill=255)
        ImageDraw.Draw(lay_out).text(p, c, font=font, fill=255, stroke_width=sw, stroke_fill=255)
        if wm:
            ImageDraw.Draw(lay_blu).text(p, c, font=font, fill=255, stroke_width=max(1, sw * 2 // 3), stroke_fill=255)
            ImageDraw.Draw(lay_fw).text(p, c, font=font, fill=255)
        else:
            ImageDraw.Draw(lay_fy).text(p, c, font=font, fill=255)
    out = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    def comp(mask, col):
        nonlocal out
        lay = Image.new('RGBA', (tw, th), col + (255,)); lay.putalpha(mask)
        out = Image.alpha_composite(out, lay)
    comp(lay_sh, (0, 0, 0)); comp(lay_out, (0, 0, 0)); comp(lay_blu, st['blue'])
    comp(lay_fy, st['yellow']); comp(lay_fw, st['white'])
    bb = out.getbbox()
    return out.crop(bb), ss


LEFT = set(range(735, 739)) | set(range(795, 804)) | set(range(2927, 2936)) | set(range(2988, 2996)) | set(range(3001, 3006))


def render(idx, text, a):
    left_hint = idx in LEFT or ':' in text
    st = measure(a)
    H, Wd = a.shape[:2]
    x0, y0, x1, y1 = st['bb']
    bh = y1 - y0; bw = x1 - x0
    wmask = white_mask_for(text, st)
    img, ss = render_line(text, wmask, st, bh * 0.82)
    # scale to bbox height
    nh = bh; nw = max(1, int(round(img.width * nh / img.height)))
    maxw = Wd - 2
    if nw > maxw: nw = maxw
    img = img.resize((nw, nh), Image.LANCZOS if ss > 1 else Image.NEAREST)
    # alignment
    cx_tex = Wd / 2; cx_bb = (x0 + x1) / 2
    edge = max(3, Wd * 0.05)
    if x0 <= edge and x1 >= Wd - edge and not left_hint:
        nx = int(round(cx_tex - nw / 2))  # 원본이 폭을 꽉 채움 → 가운데
    elif x0 <= edge:
        nx = x0
    elif abs(cx_bb - cx_tex) < Wd * 0.06:
        nx = int(round(cx_tex - nw / 2))
    else:
        nx = int(round(cx_bb - nw / 2))
    nx = max(0, min(Wd - nw, nx))
    if st['opaque_bg']:
        canvas = Image.new('RGBA', (Wd, H), st['bg'] + (255,))
    else:
        canvas = Image.new('RGBA', (Wd, H), (0, 0, 0, 0))
    canvas.alpha_composite(img, (nx, y0))
    c = np.asarray(canvas).copy()
    if not st['opaque_bg']:
        c[..., 3] = np.where(c[..., 3] >= 110, 255, 0)
    return c


def cmd_render(only=None):
    G = json.load(open(W + '/texgroups.json'))
    M = load_map()
    os.makedirs(W + '/texko', exist_ok=True)
    keys = sorted(M) if only is None else only
    pairs = []
    for k in keys:
        a = np.asarray(Image.open(W + '/texall/' + G[k][0]['png']).convert('RGBA'))
        c = render(k, M[k], a)
        Image.fromarray(c).save(W + '/texko/%d.png' % k)
        pairs.append((k, a, c))
    # comparison sheets
    per = 24
    for s in range(0, len(pairs), per):
        rows = pairs[s:s + per]
        sc = lambda im: 2 if im.shape[1] <= 330 else 1
        Wt = max(a.shape[1] * sc(a) for _, a, _ in rows) * 2 + 60
        Ht = sum(a.shape[0] * sc(a) + 4 for _, a, _ in rows)
        sh = Image.new('RGB', (Wt, Ht), (110, 110, 130)); dr = ImageDraw.Draw(sh); y = 0
        for k, a, c in rows:
            s_ = sc(a)
            for j, im in enumerate((a, c)):
                p = Image.fromarray(im).resize((im.shape[1] * s_, im.shape[0] * s_), Image.NEAREST)
                bg = Image.new('RGBA', p.size, (110, 110, 130, 255)); bg.alpha_composite(p)
                sh.paste(bg.convert('RGB'), (50 + j * (Wt - 50) // 2, y))
            dr.text((2, y + 2), str(k), fill=(255, 255, 0)); y += a.shape[0] * s_ + 4
        sh.save(W + '/texko_cmp_%02d.png' % (s // per))
    print('rendered', len(pairs))


def cmd_build():
    G = json.load(open(W + '/texgroups.json'))
    M = list(load_map())
    import glob as _g
    M += [int(os.path.basename(p).split('_')[0]) for p in _g.glob(W + '/lab/*_ko.txt')]
    M += [417]  # 타이틀 부제
    byfile = {}
    for k in sorted(set(M)):
        c = np.asarray(Image.open(W + '/texko/%d.png' % k).convert('RGBA'))
        for e in G[k]:
            enc = gxtex.encode_rgb5a3(c) if e['fmt'] == 5 else gxtex.encode_cmpr(c)
            byfile.setdefault(e['file'], []).append((e, enc))
    out = W + '/build/files'
    for f, lst in byfile.items():
        if f == 'default.dol':
            continue
        d = bytearray(open(W + '/dec/' + f, 'rb').read())
        for e, enc in lst:
            es = gxtex.arc_entries(d[e['arc']:])
            x = es[e['idx']]
            o = e['arc'] + x['off']
            assert len(enc) == gxtex.size(e['fmt'], x['w'], x['h'])
            d[o:o + len(enc)] = enc
        raw = open(W + '/ext/files/' + f, 'rb').read()
        _, end = lz02.decompress(raw, True)
        comp = lz02.compress_opt(bytes(d), raw[0], raw[end:])
        if len(comp) > len(raw): print("GROW", f, len(raw), len(comp))
        os.makedirs(os.path.dirname(out + '/' + f), exist_ok=True)
        open(out + '/' + f, 'wb').write(comp)
    print('files', len(byfile))


if __name__ == '__main__':
    if sys.argv[1] == 'render':
        cmd_render([int(x) for x in sys.argv[2:]] or None)
    else:
        cmd_build()

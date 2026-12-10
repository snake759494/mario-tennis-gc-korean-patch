"""설명 이미지(규칙/조작/말풍선) 글자 블록 검출·한글 재작성.
python labels.py detect <idx> <mode y|w>   -> work/lab/<idx>.png(번호 오버레이), <idx>.json
python labels.py apply                     -> work/texko/<idx>.png  (work/lab/<idx>_ko.txt 사용)
ko 파일: 블록번호=텍스트 (줄바꿈은 |), 블록번호는 콤마로 여러 개 합치기 가능 (첫 블록 위치에 그림)
"""
import sys, os, json, glob, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

import os as _o
ROOT = _o.path.abspath(_o.path.join(_o.path.dirname(__file__), '..', '..'))
W = ROOT + '/work'
FONT = ROOT + '/NanumSquareNeo-eHv.ttf'
FONT_PIX = ROOT + '/work/fonts/Galmuri11-Bold.ttf'


def src(k):
    G = json.load(open(W + '/texgroups.json'))
    return np.asarray(Image.open(W + '/texall/' + G[k][0]['png']).convert('RGBA')).copy()


def textmask(a, mode):
    r, g, b, al = [a[..., i].astype(int) for i in range(4)]
    if mode == 'y':
        m = (al > 100) & (r > 170) & (g > 150) & (b < 110)
    else:
        m = (al > 100) & (r > 225) & (g > 225) & (b > 225)
    return m.astype(np.uint8)


def detect(k, mode, kx=13, ky=9):
    a = src(k)
    boxes = []
    for md, base in (('y', 0), ('w', 100)):
        if md == 'w' and mode == 'y1': continue
        m = textmask(a, md)
        d = cv2.dilate(m, np.ones((ky, kx), np.uint8))
        n, lab, stats, _ = cv2.connectedComponentsWithStats(d)
        bl = []
        for i in range(1, n):
            x, y, w, h, area = stats[i]
            if m[lab == i].sum() < 15: continue
            bl.append([int(x), int(y), int(x + w), int(y + h), md])
        bl.sort(key=lambda b: (b[1] // 20, b[0]))
        boxes += [b + [base + j] for j, b in enumerate(bl)]
    os.makedirs(W + '/lab', exist_ok=True)
    json.dump(dict(mode=mode, boxes={str(b[5]): b[:5] for b in boxes}), open(W + '/lab/%d.json' % k, 'w'))
    im = Image.fromarray(a); bg = Image.new('RGBA', im.size, (110, 110, 130, 255)); bg.alpha_composite(im)
    bg = bg.convert('RGB').resize((im.width * 2, im.height * 2), Image.NEAREST)
    dr = ImageDraw.Draw(bg); f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 18)
    for x0, y0, x1, y1, md, j in boxes:
        c = (255, 0, 0) if md == 'y' else (0, 160, 255)
        dr.rectangle((x0 * 2, y0 * 2, x1 * 2, y1 * 2), outline=c, width=2)
        dr.text((x0 * 2 + 2, y0 * 2 - 16), str(j), fill=c, font=f, stroke_width=2, stroke_fill=(255, 255, 255))
    bg.save(W + '/lab/%d.png' % k)
    print(k, len(boxes))


def draw_text(lines, box, fill, outline, align='left', maxh=None, valign='center'):
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    n = len(lines)
    lh = bh / n
    ss = 4
    px = min(lh * 1.08, maxh or 999)
    tiny = px < 12
    best = None
    for fs_ in np.arange(px, 6, -0.5):
        f = ImageFont.truetype(FONT_PIX if fs_ < 12 else FONT, int(fs_ * (1 if fs_ < 12 else ss)))
        s = 1 if fs_ < 12 else ss
        sw = max(1, int(round(fs_ * s * 0.12)))
        wmax = max(f.getlength(l) for l in lines) + 2 * sw
        if wmax / s <= bw * 1.0:
            best = (fs_, f, s, sw); break
    if best is None:
        fs_ = 6; f = ImageFont.truetype(FONT_PIX, 8); s = 1; sw = 1; best = (fs_, f, s, sw)
    fs_, f, s, sw = best
    lhp = int(round(max(lh, fs_ * 1.15) * s))
    tw = int(bw * s) + 4 * sw; th = lhp * n + 4 * sw
    lay_o = Image.new('L', (tw, th)); lay_f = Image.new('L', (tw, th))
    widths = []
    for i, l in enumerate(lines):
        wl = f.getlength(l); widths.append(wl)
        if align == 'center': xx = (tw - wl) / 2
        else: xx = 2 * sw
        yy = i * lhp + (lhp - fs_ * s) / 2 + sw
        ImageDraw.Draw(lay_o).text((xx, yy), l, font=f, fill=255, stroke_width=sw, stroke_fill=255)
        ImageDraw.Draw(lay_f).text((xx, yy), l, font=f, fill=255)
    out = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    for mask, col in ((lay_o, outline), (lay_f, fill)):
        L = Image.new('RGBA', (tw, th), col + (255,)); L.putalpha(mask); out = Image.alpha_composite(out, L)
    bb = out.getbbox()
    out = out.crop(bb)
    nw, nh = out.width / s, out.height / s
    sc = min(1.0, bw / nw, (bh + 4) / nh)
    nw, nh = max(1, round(nw * sc)), max(1, round(nh * sc))
    out = out.resize((nw, nh), Image.LANCZOS if s > 1 else Image.NEAREST)
    if align == 'center': ox = x0 + (bw - nw) // 2
    else: ox = x0
    oy = y0 + (bh - nh) // 2
    return out, (int(ox), int(oy))


def apply_one(k):
    J = json.load(open(W + '/lab/%d.json' % k))
    boxes = J['boxes']; mode = J['mode']
    T = {}
    opts = {}
    for l in open(W + '/lab/%d_ko.txt' % k, encoding='utf-8'):
        l = l.rstrip('\n')
        if not l or l.startswith('#'): continue
        key, v = l.split('=', 1)
        if key == 'opt':
            for kv in v.split(','):
                a, b = kv.split(':'); opts[a] = b
            continue
        if ':' in key:
            p = key.split(':'); j = p[0]
            md = p[5] if len(p) > 5 else boxes[j][4]
            boxes[j] = [int(p[1]), int(p[2]), int(p[3]), int(p[4]), md]
            key = j
        T[key] = v
    a = src(k)
    masks = {'y': textmask(a, 'y'), 'w': textmask(a, 'w'), 'a': np.ones(a.shape[:2], np.uint8)}
    erase = np.zeros(a.shape[:2], np.uint8)
    for key in T:
        for j in key.split(','):
            x0, y0, x1, y1, md = boxes[j]
            sub = np.zeros_like(erase); sub[y0:y1, x0:x1] = 1
            dl = int(opts.get('dil', 7))
            dd = cv2.dilate(masks[md] * sub, np.ones((dl, dl), np.uint8))
            if opts.get('bg') == 'inpaint' and md != 'a': dd &= sub
            erase |= dd
    if 'flat' in opts:
        fc = np.array([int(x) for x in opts['flat'].split('-')])
        b = a.copy()
        for key in T:
            x0, y0, x1, y1, md = boxes[key.split(',')[0]]
            reg = b[y0:y1, x0:x1].astype(int)
            msk = (np.abs(reg - fc).sum(-1) > 24) & ((reg[..., 2] >= reg[..., 0] - 10) | (reg[..., :3].sum(-1) < 250))
            reg[msk] = fc
            b[y0:y1, x0:x1] = reg
    elif opts.get('bg') != 'inpaint':
        b = a.copy(); b[erase > 0, 3] = 0
    else:
        rgb = cv2.cvtColor(np.ascontiguousarray(a[..., :3]), cv2.COLOR_RGB2BGR)
        e2 = cv2.dilate(erase, np.ones((3, 3), np.uint8))
        rgb = cv2.inpaint(rgb, e2 * 255, 5, cv2.INPAINT_TELEA)
        b = a.copy(); b[..., :3] = cv2.cvtColor(rgb, cv2.COLOR_BGR2RGB)
        b[..., 3] = cv2.inpaint(np.ascontiguousarray(a[..., 3]), e2 * 255, 5, cv2.INPAINT_TELEA)
    img = Image.fromarray(b)
    for key, v in T.items():
        js = key.split(',')
        md = boxes[js[0]][4]
        fill = (255, 240, 0) if md == 'y' else (160, 230, 40) if False else (255, 255, 255)
        if 'fill' in opts: fill = tuple(int(opts['fill'][i:i + 2], 16) for i in (0, 2, 4))
        bx = [min(boxes[j][0] for j in js), min(boxes[j][1] for j in js), max(boxes[j][2] for j in js), max(boxes[j][3] for j in js)]
        pad = 3
        bx = [bx[0] + pad, bx[1] + pad - 1, bx[2] - pad, bx[3] - pad + 1]
        if v == '': continue
        if v.startswith('#'):
            _, hx, v = v.split('#', 2); fill = tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4))
        mh = None
        if v.startswith('@'):
            _, mh, v = v.split('@', 2); mh = float(mh)
        lines = v.split('|')
        t, pos = draw_text(lines, bx, fill, (0, 0, 0), opts.get('align', 'left'), maxh=mh)
        img.alpha_composite(t, pos)
    c = np.asarray(img).copy()
    if 'flat' not in opts: c[..., 3] = np.where(c[..., 3] >= 110, 255, 0)
    os.makedirs(W + '/texko', exist_ok=True)
    Image.fromarray(c).save(W + '/texko/%d.png' % k)
    return c


if __name__ == '__main__':
    if sys.argv[1] == 'detect':
        kx = int(sys.argv[4]) if len(sys.argv) > 4 else 13
        ky = int(sys.argv[5]) if len(sys.argv) > 5 else 9
        detect(int(sys.argv[2]), sys.argv[3], kx, ky)
    else:
        ks = [int(x) for x in sys.argv[2:]] or sorted(int(os.path.basename(p).split('_')[0]) for p in glob.glob(W + '/lab/*_ko.txt'))
        for k in ks:
            c = apply_one(k)
            im = Image.fromarray(c); bg = Image.new('RGBA', im.size, (110, 110, 130, 255)); bg.alpha_composite(im)
            bg.convert('RGB').save(W + '/lab/%d_out.png' % k)
        print('applied', ks)

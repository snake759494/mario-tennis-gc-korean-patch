"""main.dol 한글화: 한글 글리프(24x24 2bpp) 삽입 + 메시지 재작성.
usage: python build_text.py <orig main.dol> <out main.dol> <ko.txt> [preview.png]
"""
import sys, os, re, struct, numpy as np
from PIL import Image, ImageDraw, ImageFont
import charmap

BASE_FILE = 0xc794c          # glyph idx 0 (addr 0x800ca94c)
GSZ = 0x90
MSG_TBL = 0xda6ec            # message table (file offset)
MSG_END = 0xe30ee            # end of original message strings
LATIN_EXT = (0xd466c, 0xda6ec)  # unreachable latin-1 font (free)
KEEP = set(' ゛゜ー。「」、・？！＆→（）★×')
FONT = os.path.join(os.path.dirname(__file__), '..', '..', 'NanumSquareNeo-dEb.ttf')


def parse_ko(path):
    t = open(path, encoding='utf-8').read()
    p = re.split(r'^#(\d+)\n', t, flags=re.M)
    m = {int(p[i]): p[i + 1].rstrip('\n') for i in range(1, len(p), 2)}
    return [m[i] for i in range(len(m))]


def tokens(s):
    return re.findall(r'\{07:[0-9A-F]{2}\}|\{[0-9A-F]{2}\}|.', s, flags=re.S)


def render(ch, font, size=24):
    im = Image.new('L', (48, 48))
    dr = ImageDraw.Draw(im)
    dr.text((24, 24), ch, font=font, fill=255, anchor='mm')
    a = np.asarray(im, np.float32)
    ys, xs = np.nonzero(a > 20)
    out = np.zeros((24, 24), np.float32)
    if len(ys):
        cy = (ys.min() + ys.max()) / 2; cx = (xs.min() + xs.max()) / 2
        oy = int(round(cy - 11.5)); ox = int(round(cx - 11.0))
        out = a[oy:oy + 24, ox:ox + 24]
    q = np.clip(np.round(out / 255 * 3), 0, 3).astype(np.uint8)
    return q


def pack(g):
    t = g.reshape(3, 8, 3, 8).swapaxes(1, 2).reshape(-1)  # 3x3 tiles, row-major
    b = (t[0::4] << 6) | (t[1::4] << 4) | (t[2::4] << 2) | t[3::4]
    return b.astype(np.uint8).tobytes()


def main():
    src, dst, ko = sys.argv[1:4]
    d = bytearray(open(src, 'rb').read())
    msgs = parse_ko(ko)
    chars = sorted({c for s in msgs for c in tokens(s) if len(c) == 1 and ord(c) >= 0x80 and c not in KEEP})
    jp_idx = {c: i for i, c in enumerate(charmap.JP)}
    for c in chars:
        if not ('\uac00' <= c <= '\ud7a3'):
            raise SystemExit('unsupported char %r' % c)
    # free slots
    slots = [i for i, c in enumerate(charmap.JP) if i > 0 and c not in KEEP]
    a0 = (LATIN_EXT[0] - BASE_FILE + GSZ - 1) // GSZ
    a1 = (LATIN_EXT[1] - BASE_FILE) // GSZ
    slots += list(range(a0, a1))
    # encode messages first (needs idx) -> two passes: assign tail later
    need_tail = max(0, len(chars) - len(slots))
    # message bytes size estimate with 2-byte chars
    def enc(s, cmap):
        out = bytearray()
        for t in tokens(s):
            if t.startswith('{07:'):
                out += bytes([7, int(t[4:6], 16)])
            elif t.startswith('{') and len(t) == 4:
                out.append(int(t[1:3], 16))
            elif t == '\n':
                out.append(1)
            elif ord(t) < 0x80:
                out.append(ord(t))
            else:
                i = cmap[t]
                out += bytes([0x80 | (i >> 8), i & 0xff])
        out.append(0)
        return bytes(out)
    # dummy map for sizing
    dummy = {c: 0x100 for c in chars}
    dummy.update({c: jp_idx[c] for c in KEEP})
    uniq = list(dict.fromkeys(msgs))
    blob_len = 4 * (len(msgs) + 1) + sum(len(enc(s, dummy)) for s in uniq)
    tail_start = MSG_TBL + blob_len
    t0 = (tail_start - BASE_FILE + GSZ - 1) // GSZ
    t1 = (MSG_END - BASE_FILE) // GSZ
    slots += list(range(t0, t1))
    if len(chars) > len(slots):
        raise SystemExit('glyph overflow: need %d have %d (tail %d)' % (len(chars), len(slots), t1 - t0))
    cmap = {c: jp_idx[c] for c in KEEP}
    font = ImageFont.truetype(FONT, 21)
    glyph_img = {}
    for c, i in zip(chars, slots):
        cmap[c] = i
        g = render(c, font)
        glyph_img[c] = g
        o = BASE_FILE + i * GSZ
        d[o:o + GSZ] = pack(g)
    # write messages
    pos = {}
    blob = bytearray()
    strs_off = 4 * (len(msgs) + 1)
    for s in uniq:
        pos[s] = strs_off + len(blob)
        blob += enc(s, cmap)
    tbl = b''.join(struct.pack('>I', pos[s]) for s in msgs) + b'\xff\xff\xff\xff'
    assert MSG_TBL + len(tbl) + len(blob) <= BASE_FILE + t0 * GSZ
    d[MSG_TBL:MSG_TBL + len(tbl) + len(blob)] = tbl + blob
    # zero the gap between text end and tail glyphs
    e = MSG_TBL + len(tbl) + len(blob)
    d[e:BASE_FILE + t0 * GSZ] = bytes(BASE_FILE + t0 * GSZ - e)
    open(dst, 'wb').write(d)
    print('chars', len(chars), 'slots', len(slots), 'msg bytes', len(tbl) + len(blob))
    if len(sys.argv) > 4:
        cols = 32; rows = (len(chars) + cols - 1) // cols
        cv = np.zeros((rows * 26, cols * 26), np.uint8)
        for k, c in enumerate(chars):
            cv[(k // cols) * 26 + 1:(k // cols) * 26 + 25, (k % cols) * 26 + 1:(k % cols) * 26 + 25] = glyph_img[c] * 85
        Image.fromarray(cv).resize((cv.shape[1] * 2, cv.shape[0] * 2), 0).save(sys.argv[4])


if __name__ == '__main__':
    main()

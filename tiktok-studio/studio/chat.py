"""2D-chatscherm voor 'appjes'-momenten (eigen ontwerp: oranje bubbels = kanaalkleur).

In een script:

  - say: "Je appt haar. Gelukkig nieuwjaar."
    chat:
      name: "NIET APPEN"         # naam bovenaan
      sub: "online"              # of "typt..." (wordt oranje)
      avatar: "#A8432A"          # kleur van het rondje (of een emoji)
      msgs:
        - {from: me, text: "Gelukkig nieuwjaar ❤️", time: "00:01"}
        - {from: them, text: "Wie is dit?"}
        - {from: them, who: "Oma", text: "👍"}          # groepsapp: naam boven de bubbel
        - {from: them, who: "Broertje", video: "0:14"}  # filmpje
        - {from: them, who: "Oma", foto: sneeuw}         # foto (een straat onder de sneeuw)
        - {info: "Papa heeft de groep verlaten"}         # grijze regel in het midden
      status: "Gelezen"          # onder je laatste eigen bericht
      typing: true               # drie puntjes
      draft: "Ik mis je"         # tekst in het invoerveld
    then: [{at: Gelezen, chat: {status: "Gelezen"}}]   # wissels zoals bij 3D-shots

Inkomend gesprek (volledig belscherm i.p.v. chat):

    chat:
      call: ringing             # ringing | active | ended
      name: "Karin 😘"
      avatar: "#D9467A"
      timer: "00:04"            # bij active
      speaker: true             # luidspreker-knop aan

Emoji's werken als er een kleuren-emoji-lettertype op de computer staat (Noto Color Emoji
op Linux, Apple Color Emoji op een Mac); anders worden ze weggelaten.
"""
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F_BOLD = os.path.join(ROOT, "assets", "fonts", "Montserrat-ExtraBold.ttf")
F_SEMI = os.path.join(ROOT, "assets", "fonts", "Montserrat-SemiBold.ttf")
EMOJI_FONTS = ["/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", "/usr/share/fonts/noto/NotoColorEmoji.ttf",
               "/System/Library/Fonts/Apple Color Emoji.ttc", "C:/Windows/Fonts/seguiemj.ttf"]

ORANGE = (242, 106, 27)
THEM = (38, 48, 73)
BG1, BG2 = (18, 26, 43), (10, 14, 24)
MUTED = (143, 160, 191)
NAME_COLS = [(255, 179, 71), (110, 210, 255), (255, 120, 170), (140, 230, 140), (200, 160, 255)]

_cache = {}


def _font(path, size):
    k = (path, size)
    if k not in _cache:
        _cache[k] = ImageFont.truetype(path, size)
    return _cache[k]


def _emoji_font():
    if "emoji" not in _cache:
        _cache["emoji"] = None
        for p in EMOJI_FONTS:
            if os.path.exists(p):
                for size in (109, 160, 96, 64):
                    try:
                        _cache["emoji"] = (ImageFont.truetype(p, size), size)
                        break
                    except OSError:
                        continue
            if _cache["emoji"]:
                break
    return _cache["emoji"]


def is_emoji(c):
    o = ord(c)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or 0x2B00 <= o <= 0x2BFF or o in (0x200D, 0xFE0F)


def _emoji_img(ch, px):
    ef = _emoji_font()
    if not ef:
        return None
    key = ("e", ch, px)
    if key not in _cache:
        f, size = ef
        im = Image.new("RGBA", (int(size * 1.6), int(size * 1.6)), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((size * 0.05, size * 0.05), ch, font=f, embedded_color=True)
        bb = im.getbbox()
        if not bb:
            _cache[key] = None
        else:
            im = im.crop(bb)
            s = px / max(im.size)
            _cache[key] = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    return _cache[key]


def _segments(text):
    """Splits tekst in stukken gewone tekst en losse emoji (ZWJ/FE0F worden genegeerd)."""
    out, buf = [], ""
    for c in text:
        if ord(c) in (0x200D, 0xFE0F):
            continue
        if is_emoji(c):
            if buf:
                out.append(("t", buf)); buf = ""
            out.append(("e", c))
        else:
            buf += c
    if buf:
        out.append(("t", buf))
    return out


def _measure(text, font):
    w = 0
    for kind, s in _segments(text):
        if kind == "t":
            w += font.getlength(s)
        elif _emoji_font():
            w += font.size * 1.15
    return w


def _draw_text(im, xy, text, font, fill):
    d = ImageDraw.Draw(im)
    x, y = xy
    for kind, s in _segments(text):
        if kind == "t":
            d.text((x, y), s, font=font, fill=fill)
            x += font.getlength(s)
        else:
            e = _emoji_img(s, int(font.size * 1.05))
            if e is not None:
                im.alpha_composite(e, (int(x + font.size * 0.05), int(y + font.size * 0.05)))
                x += font.size * 1.15


def _wrap(text, font, maxw):
    lines, cur = [], ""
    for word in text.split(" "):
        t = (cur + " " + word).strip()
        if cur and _measure(t, font) > maxw:
            lines.append(cur); cur = word
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines or [""]


def _only_emoji(text):
    segs = _segments(text.strip())
    return bool(segs) and all(k == "e" for k, _ in segs) and len(segs) <= 3 and _emoji_font() is not None


def _btn(im, cx, cy, r, fill, icon=None, label=None, rot=0, sx=1.0, active=False, white=False):
    d = ImageDraw.Draw(im)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
    if icon:
        e = _emoji_img(icon, int(r * 1.05))
        if e is not None:
            if white:  # witte silhouet (zoals echte belknoppen)
                a = e.getchannel("A")
                e = Image.new("RGBA", e.size, (255, 255, 255, 255))
                e.putalpha(a)
            if rot:
                e = e.rotate(rot, resample=Image.BICUBIC, expand=True)
            im.alpha_composite(e, (int(cx - e.width / 2), int(cy - e.height / 2)))
    if label:
        d.text((cx, cy + r + int(48 * sx)), label, font=_font(F_SEMI, int(38 * sx)),
               fill=(245, 247, 252) if active else (190, 200, 220), anchor="mm")


def _draw_call(chat, w, h, out):
    sx = w / 1188

    def S(v):
        return int(v * sx)

    state = chat.get("call", "ringing")
    im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    c1, c2 = (58, 28, 70), (12, 14, 30)
    if state == "ended":
        c1 = (40, 24, 30)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)) + (255,))
    # avatar met golvende ringen als hij overgaat
    av = chat.get("avatar", "#D9467A")
    name = str(chat.get("name", "Onbekend"))
    cx, cy, r = w // 2, S(620), S(200)
    if state == "ringing":
        for k, a in ((3, 40), (2, 70), (1, 110)):
            rr = r + S(55) * k
            ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(ov).ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(255, 255, 255, a // 3))
            im.alpha_composite(ov)
    d = ImageDraw.Draw(im)
    if isinstance(av, str) and av.startswith("#"):
        col = tuple(int(av[i:i + 2], 16) for i in (1, 3, 5))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
        letter = next((c for c in name if c.isalnum()), "?").upper()
        d.text((cx, cy + S(8)), letter, font=_font(F_BOLD, S(190)), fill=(255, 255, 255), anchor="mm")
    else:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(70, 60, 96))
        e = _emoji_img(str(av), S(230))
        if e is not None:
            im.alpha_composite(e, (cx - e.width // 2, cy - e.height // 2))
    d.text((cx, S(190)), chat.get("top", "Spraakoproep"), font=_font(F_SEMI, S(40)), fill=(200, 205, 225), anchor="mm")
    nf = _font(F_BOLD, S(96))
    nw = _measure(name, nf)
    _draw_text(im, (cx - nw / 2, S(880)), name, nf, (255, 255, 255))
    sub = {"ringing": "belt je...", "active": str(chat.get("timer", "00:01")), "ended": "Gesprek beëindigd"}[state]
    d = ImageDraw.Draw(im)
    d.text((cx, S(1040)), chat.get("sub", sub), font=_font(F_SEMI, S(50)),
           fill=(255, 120, 120) if state == "ended" else (210, 215, 235), anchor="mm")
    by = S(1880)
    red, green, grey = (230, 60, 60), (52, 199, 89), (70, 74, 96)
    if state == "ringing":
        _btn(im, S(300), by, S(105), red, "📞", "Weigeren", rot=225, sx=sx, white=True)
        _btn(im, w - S(300), by, S(105), green, "📞", "Accepteren", sx=sx, white=True)
    else:
        dim = state == "ended"
        spk = bool(chat.get("speaker"))
        _btn(im, S(240), by, S(90), grey, "🔇", "Dempen", sx=sx)
        _btn(im, w // 2, by, S(90), (245, 245, 250) if spk else grey, "🔊", "Luidspreker", sx=sx, active=spk)
        _btn(im, w - S(240), by, S(90), (110, 50, 50) if dim else red, "📞", "Ophangen", rot=225, sx=sx, white=True)
    im.convert("RGB").save(out)


def draw(chat, w, h, out):
    if chat.get("call"):
        return _draw_call(chat, w, h, out)
    sx = w / 1188  # alles is ontworpen op 1188x2112
    im = Image.new("RGBA", (w, h), BG2 + (255,))
    d = ImageDraw.Draw(im)
    for y in range(h):  # verloopje
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(BG1[i] * (1 - t) + BG2[i] * t) for i in range(3)) + (255,))

    def S(v):
        return int(v * sx)

    top, hb = S(96), S(210)

    # ---- berichten (worden onderaan uitgelijnd en scrollen omhoog, zodat de ondertitels vrij blijven)
    mf = _font(F_SEMI, S(60))
    whof = _font(F_BOLD, S(40))
    tf = _font(F_SEMI, S(30))
    infof = _font(F_SEMI, S(40))
    pad_x, pad_y, gap = S(36), S(26), S(26)
    maxw = S(860)
    blocks = []
    who_cols = {}
    msgs = list(chat.get("msgs", []))
    if chat.get("typing"):
        msgs.append({"from": "them", "typing": True})
    last_me = max((i for i, m in enumerate(msgs) if m.get("from") == "me"), default=None)
    for i, m in enumerate(msgs):
        me = m.get("from") == "me"
        who = m.get("who") if not me else None
        if who and who not in who_cols:
            who_cols[who] = NAME_COLS[len(who_cols) % len(NAME_COLS)]
        b = {"me": me, "who": who, "m": m}
        if m.get("typing"):
            b["w"], b["h"] = S(190), S(100)
        elif m.get("info"):
            b["info"] = True
            b["w"], b["h"] = int(infof.getlength(str(m["info"])) + S(70)), S(80)
        elif m.get("video") or m.get("foto"):
            b["w"], b["h"] = S(560) + 2 * S(14), S(330) + 2 * S(14) + (S(48) if who else 0)
        elif _only_emoji(str(m.get("text", ""))):
            b["emoji"] = True
            n = len(_segments(m["text"]))
            b["w"], b["h"] = S(190) * n, S(190) + (S(48) if who else 0)
        else:
            lines = _wrap(str(m.get("text", "")), mf, maxw - 2 * pad_x)
            b["lines"] = lines
            lw = max(_measure(l, mf) for l in lines)
            if who:
                lw = max(lw, whof.getlength(who))
            tw = tf.getlength(m["time"]) + S(20) if m.get("time") else 0
            b["w"] = int(max(lw, S(60)) + 2 * pad_x + (tw if len(lines) == 1 else 0))
            b["h"] = int(len(lines) * S(76) + 2 * pad_y + (S(52) if who else 0) + (S(30) if (m.get("time") and len(lines) > 1) else 0))
        b["extra"] = (S(56) if (i == last_me and chat.get("status")) else 0) + (S(56) if m.get("react") else 0)
        blocks.append(b)
    y_top, y_bottom = top + hb + S(60), S(1250)
    total = sum(b["h"] + b["extra"] + gap for b in blocks)
    y = y_top if total <= y_bottom - y_top else y_bottom - total
    for i, b in enumerate(blocks):
        m = b["m"]
        x = w - S(80) - b["w"] if b["me"] else S(80)
        if y + b["h"] < y_top - S(20):  # weggescrold
            y += b["h"] + b["extra"] + gap
            continue
        if b.get("info"):
            x = (w - b["w"]) // 2
            d.rounded_rectangle([x, y, x + b["w"], y + b["h"]], radius=S(40), fill=(30, 38, 58))
            d.text((w // 2, y + b["h"] // 2), str(m["info"]), font=infof, fill=(200, 208, 222), anchor="mm")
            y += b["h"] + b["extra"] + gap
            continue
        fill = ORANGE if b["me"] else THEM
        if b.get("emoji"):
            yy = y
            if b["who"]:
                d.text((x + S(10), yy), b["who"], font=whof, fill=who_cols[b["who"]]); yy += S(48)
            ex = x
            for _, ch in _segments(m["text"]):
                e = _emoji_img(ch, S(170))
                if e is not None:
                    im.alpha_composite(e, (int(ex), int(yy)))
                ex += S(190)
        else:
            d.rounded_rectangle([x, y, x + b["w"], y + b["h"]], radius=S(40), fill=fill)
            if m.get("typing"):
                for k in range(3):
                    dx = x + S(52) + k * S(43)
                    d.ellipse([dx - S(13), y + S(37), dx + S(13), y + S(63)], fill=(170, 180, 200) if k != 1 else (215, 222, 235))
            elif m.get("video"):
                yy = y + S(14)
                if b["who"]:
                    d.text((x + S(26), yy + S(4)), b["who"], font=whof, fill=who_cols[b["who"]]); yy += S(48)
                vx0, vy0 = x + S(14), yy
                d.rounded_rectangle([vx0, vy0, vx0 + S(560), vy0 + S(330)], radius=S(28), fill=(14, 16, 22))
                # 'beeld' in het filmpje: wazige vormen
                d.ellipse([vx0 + S(180), vy0 + S(60), vx0 + S(380), vy0 + S(260)], fill=(60, 66, 80))
                ccx, ccy = vx0 + S(280), vy0 + S(165)
                d.ellipse([ccx - S(56), ccy - S(56), ccx + S(56), ccy + S(56)], fill=(255, 255, 255, 230))
                d.polygon([(ccx - S(18), ccy - S(30)), (ccx - S(18), ccy + S(30)), (ccx + S(32), ccy)], fill=(20, 20, 26))
                d.text((vx0 + S(24), vy0 + S(272)), str(m["video"]), font=tf, fill=(240, 240, 240))
            elif m.get("foto"):  # foto: een straat onder de sneeuw (foto: sneeuw)
                yy = y + S(14)
                if b["who"]:
                    d.text((x + S(26), yy + S(4)), b["who"], font=whof, fill=who_cols[b["who"]]); yy += S(48)
                vx0, vy0, fw, fh = x + S(14), yy, S(560), S(330)
                ph = Image.new("RGBA", (fw, fh), (196, 208, 222, 255))
                pd = ImageDraw.Draw(ph)
                fpath = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), str(m["foto"]))
                if os.path.isfile(fpath):  # foto: pad naar een plaatje (bv. een gerenderd beeld uit de video)
                    src = Image.open(fpath).convert("RGBA")
                    sc_ = max(fw / src.width, fh / src.height)
                    src = src.resize((int(src.width * sc_ + 1), int(src.height * sc_ + 1)), Image.LANCZOS)
                    fy0 = int((src.height - fh) * m.get("foto_y", 0.5))
                    ph = src.crop(((src.width - fw) // 2, fy0, (src.width - fw) // 2 + fw, fy0 + fh))
                    pd = None
                if pd is not None:  # geen plaatje: zelf een besneeuwde straat tekenen
                    pd.rectangle([0, int(fh * 0.62), fw, fh], fill=(244, 247, 251))
                    for i, (hx, hc) in enumerate(((0.04, (122, 59, 46)), (0.3, (181, 82, 59)), (0.56, (142, 106, 78)), (0.8, (122, 59, 46)))):
                        x0, x1 = int(fw * hx), int(fw * (hx + 0.2))
                        pd.rectangle([x0, int(fh * 0.3), x1, int(fh * 0.64)], fill=hc)
                        pd.polygon([(x0 - S(8), int(fh * 0.31)), ((x0 + x1) // 2, int(fh * 0.12)), (x1 + S(8), int(fh * 0.31))], fill=(246, 248, 252))
                        for wx in (0.25, 0.6):
                            wx0 = x0 + int((x1 - x0) * wx)
                            pd.rectangle([wx0, int(fh * 0.4), wx0 + S(26), int(fh * 0.5)], fill=(255, 214, 140))
                    cx_, gy = int(fw * 0.5), int(fh * 0.86)
                    for (r, dy) in ((S(46), 0), (S(34), S(70)), (S(24), S(124))):
                        pd.ellipse([cx_ - r, gy - dy - r, cx_ + r, gy - dy + r], fill=(255, 255, 255), outline=(200, 208, 220), width=S(3))
                    pd.polygon([(cx_, gy - S(126)), (cx_ + S(30), gy - S(120)), (cx_, gy - S(114))], fill=(242, 106, 27))
                    import random as _r
                    rr = _r.Random(4)
                    for i in range(70):
                        fx, fy, fr = rr.uniform(0, fw), rr.uniform(0, fh), rr.uniform(S(3), S(7))
                        pd.ellipse([fx - fr, fy - fr, fx + fr, fy + fr], fill=(255, 255, 255, 235))
                mask = Image.new("L", (fw, fh), 0)
                ImageDraw.Draw(mask).rounded_rectangle([0, 0, fw - 1, fh - 1], radius=S(28), fill=255)
                im.paste(ph, (int(vx0), int(vy0)), mask)
            else:
                yy = y + pad_y
                if b["who"]:
                    d.text((x + pad_x, yy), b["who"], font=whof, fill=who_cols[b["who"]]); yy += S(52)
                for line in b["lines"]:
                    _draw_text(im, (x + pad_x, yy), line, mf, (255, 255, 255) if b["me"] else (242, 244, 248))
                    yy += S(76)
                if m.get("time"):
                    tc = (255, 222, 200) if b["me"] else (150, 162, 190)
                    d.text((x + b["w"] - pad_x, y + b["h"] - S(18)), m["time"], font=tf, fill=tc, anchor="rs")
        y2 = y + b["h"]
        if m.get("react"):
            rt = str(m["react"])
            rw = int(_measure(rt, tf)) + S(40)
            rx = x + b["w"] - rw - S(10) if b["me"] else x + S(20)
            d.rounded_rectangle([rx, y2 - S(14), rx + rw, y2 + S(42)], radius=S(28), fill=(52, 64, 94), outline=BG2, width=S(5))
            _draw_text(im, (rx + S(20), y2 - S(4)), rt, tf, (240, 240, 240))
            y2 += S(56)
        if i == last_me and chat.get("status"):
            d.text((w - S(84), y2 + S(14)), str(chat["status"]), font=_font(F_SEMI, S(32)), fill=MUTED, anchor="ra")
            y2 += S(56)
        y = y2 + gap

    def header():
        d = ImageDraw.Draw(im)
        top, hb = S(96), S(210)
        d.rectangle([0, 0, w, top + hb], fill=(24, 33, 54, 255))
        d.text((S(70), top + S(52)), "<", font=_font(F_BOLD, S(70)), fill=(230, 236, 245))
        av = chat.get("avatar", "#A8432A")
        cx, cy, r = S(205), top + S(105), S(62)
        name = str(chat.get("name", "Chat"))
        if isinstance(av, str) and av.startswith("#"):
            col = tuple(int(av[i:i + 2], 16) for i in (1, 3, 5))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
            letter = next((c for c in name if c.isalnum()), "?").upper()
            f = _font(F_BOLD, S(58))
            d.text((cx, cy + S(3)), letter, font=f, fill=(255, 255, 255), anchor="mm")
        else:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(48, 60, 88))
            e = _emoji_img(str(av), S(80))
            if e is not None:
                im.alpha_composite(e, (cx - e.width // 2, cy - e.height // 2))
        nf = _font(F_BOLD, S(56))
        _draw_text(im, (S(295), top + S(42)), name, nf, (245, 247, 252))
        sub = chat.get("sub", "")
        if chat.get("typing") and not sub:
            sub = "typt..."
        if sub:
            d.text((S(297), top + S(112)), sub, font=_font(F_SEMI, S(36)),
                   fill=ORANGE if "typ" in sub else MUTED)


    header()

    # ---- invoerveld
    iy = S(1870)
    d.rounded_rectangle([S(70), iy, w - S(200), iy + S(110)], radius=S(55), fill=(27, 36, 56))
    draft = chat.get("draft")
    _draw_text(im, (S(115), iy + S(30)), str(draft) if draft else "Bericht", mf if draft else _font(F_SEMI, S(44)),
               (245, 247, 252) if draft else (111, 124, 150))
    if draft and chat.get("cursor", True):
        cxr = S(115) + _measure(str(draft), mf) + S(6)
        d.rectangle([cxr, iy + S(28), cxr + S(5), iy + S(84)], fill=ORANGE)
    bx, by = w - S(130), iy + S(55)
    d.ellipse([bx - S(55), by - S(55), bx + S(55), by + S(55)], fill=ORANGE)
    d.polygon([(bx - S(20), by - S(28)), (bx - S(20), by + S(28)), (bx + S(28), by)], fill=(255, 255, 255))
    im.convert("RGB").save(out)

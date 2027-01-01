#!/usr/bin/env python3
"""SafeAction Agent logo directions (3 options for Hamse to choose)."""
import math, os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__))
PURPLE = (48, 33, 122)      # #30217a
TEAL = (15, 181, 168)       # #0fb5a8
DARK = (28, 24, 64)
GREY = (95, 100, 120)
LIGHT = (247, 248, 252)
SS = 3  # supersample

BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

def font(path, size):
    return ImageFont.truetype(path, int(size))

def gradient(w, h, c1=PURPLE, c2=TEAL):
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        for x in range(0, w, 4):
            t = (x / w * 0.55 + y / h * 0.45)
            c = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
            for dx in range(4):
                if x + dx < w:
                    px[x + dx, y] = c
    return img

def grad_fill(base, mask, c1=PURPLE, c2=TEAL):
    g = gradient(base.width, base.height, c1, c2).convert("RGBA")
    base.paste(g, (0, 0), mask)

def shield_points(cx, cy, w, h):
    """Smooth shield outline points."""
    pts = []
    # top edge left->right with slight curve, sides down to bottom point
    top = cy - h / 2
    for i in range(21):  # top arc
        t = i / 20
        x = cx - w / 2 + w * t
        y = top + h * 0.06 * math.sin(math.pi * t) * -1 + h * 0.03
        pts.append((x, y))
    for i in range(1, 41):  # right side to bottom point
        t = i / 40
        x = cx + (w / 2) * math.cos(t * math.pi / 2) ** 0.55
        y = top + h * 0.03 + (h * 0.97) * (t ** 1.15)
        pts.append((x, y))
    for i in range(39, -1, -1):  # left side up
        t = i / 40
        x = cx - (w / 2) * math.cos(t * math.pi / 2) ** 0.55
        y = top + h * 0.03 + (h * 0.97) * (t ** 1.15)
        pts.append((x, y))
    return pts

def check(draw, cx, cy, s, color, width):
    pts = [(cx - 0.42 * s, cy + 0.02 * s), (cx - 0.13 * s, cy + 0.32 * s),
           (cx + 0.45 * s, cy - 0.34 * s)]
    draw.line(pts, fill=color, width=int(width), joint="curve")
    for p in pts:
        r = width / 2
        draw.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=color)

def icon1(S):
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # ghost duplicate shield behind, offset top-right (the blocked duplicate)
    ghost = shield_points(S * 0.56, S * 0.44, S * 0.62, S * 0.74)
    d.line(ghost + [ghost[0]], fill=TEAL + (110,), width=int(S * 0.022), joint="curve")
    # main shield gradient
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    md.polygon(shield_points(S * 0.47, S * 0.50, S * 0.64, S * 0.78), fill=255)
    grad_fill(img, mask)
    d = ImageDraw.Draw(img)
    # inner white outline
    inner = shield_points(S * 0.47, S * 0.50, S * 0.52, S * 0.66)
    d.line(inner + [inner[0]], fill=(255, 255, 255, 200), width=int(S * 0.016), joint="curve")
    check(d, S * 0.47, S * 0.48, S * 0.42, (255, 255, 255, 255), S * 0.085)
    # 1x badge bottom-right
    bx, by, br = S * 0.76, S * 0.78, S * 0.145
    d.ellipse([bx - br, by - br, bx + br, by + br], fill=(255, 255, 255, 255))
    d.ellipse([bx - br * 0.88, by - br * 0.88, bx + br * 0.88, by + br * 0.88], fill=PURPLE + (255,))
    f = font(BOLD, S * 0.115)
    d.text((bx, by - S * 0.008), "1×", font=f, fill=(255, 255, 255, 255), anchor="mm")
    return img

def icon2(S):
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    # guard ring gradient (thick arc, gap at top)
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    r = S * 0.40
    md.arc([S/2 - r, S/2 - r, S/2 + r, S/2 + r], start=-55, end=235, fill=255, width=int(S * 0.075))
    grad_fill(img, mask)
    d = ImageDraw.Draw(img)
    # ring end caps
    for ang in (-55, 235):
        x = S/2 + r * math.cos(math.radians(ang)); y = S/2 + r * math.sin(math.radians(ang))
        cr = S * 0.0375
        col = TEAL if ang == -55 else PURPLE
        d.ellipse([x - cr, y - cr, x + cr, y + cr], fill=col + (255,))
    # bot head
    hx0, hy0, hx1, hy1 = S * 0.30, S * 0.36, S * 0.70, S * 0.68
    mask2 = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask2).rounded_rectangle([hx0, hy0, hx1, hy1], radius=S * 0.10, fill=255)
    grad_fill(img, mask2)
    d = ImageDraw.Draw(img)
    # antenna
    d.line([(S/2, hy0), (S/2, S * 0.26)], fill=PURPLE + (255,), width=int(S * 0.035))
    d.ellipse([S/2 - S*0.045, S*0.20, S/2 + S*0.045, S*0.29], fill=TEAL + (255,))
    d.ellipse([S/2 - S*0.018, S*0.227, S/2 + S*0.018, S*0.263], fill=(255,255,255,255))
    # ears
    for ex in (S * 0.265, S * 0.735):
        d.rounded_rectangle([ex - S*0.028, S*0.47, ex + S*0.028, S*0.58], radius=S*0.025, fill=TEAL + (255,))
    # face screen
    d.rounded_rectangle([S*0.345, S*0.415, S*0.655, S*0.625], radius=S*0.07, fill=(255,255,255,255))
    for ex in (S * 0.435, S * 0.565):
        d.ellipse([ex - S*0.032, S*0.475, ex + S*0.032, S*0.54], fill=PURPLE + (255,))
        d.ellipse([ex - S*0.011, S*0.488, ex + S*0.011, S*0.51], fill=(255,255,255,255))
    d.arc([S*0.45, S*0.52, S*0.55, S*0.61], start=15, end=165, fill=TEAL + (255,), width=int(S*0.022))
    # coin chip bottom-left
    cx, cy, cr = S * 0.20, S * 0.80, S * 0.115
    d.ellipse([cx-cr, cy-cr, cx+cr, cy+cr], fill=(255,255,255,255))
    d.ellipse([cx-cr*0.87, cy-cr*0.87, cx+cr*0.87, cy+cr*0.87], fill=TEAL + (255,))
    d.text((cx, cy - S*0.006), "$", font=font(BOLD, S*0.13), fill=(255,255,255,255), anchor="mm")
    # chat bubble chip bottom-right
    bx, by = S * 0.80, S * 0.80
    d.ellipse([bx-S*0.125, by-S*0.125, bx+S*0.125, by+S*0.125], fill=(255,255,255,255))
    d.rounded_rectangle([bx-S*0.085, by-S*0.065, bx+S*0.085, by+S*0.045], radius=S*0.035, fill=PURPLE + (255,))
    d.polygon([(bx-S*0.03, by+S*0.04), (bx+S*0.02, by+S*0.04), (bx-S*0.045, by+S*0.095)], fill=PURPLE + (255,))
    for i, dx in enumerate((-0.045, 0.0, 0.045)):
        d.ellipse([bx+S*dx-S*0.013, by-S*0.023, bx+S*dx+S*0.013, by+S*0.003], fill=(255,255,255,255))
    return img

def bez(p0, p1, p2, p3, n=60):
    pts = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        x = u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0]
        y = u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]
        pts.append((x, y))
    return pts

def icon3(S):
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    # S path bottom-left -> top-right (two beziers), thick stroke mask
    a = bez((0.34,0.80),(0.20,0.68),(0.30,0.52),(0.50,0.50))
    b = bez((0.50,0.50),(0.70,0.48),(0.80,0.34),(0.64,0.22))
    pts = [(x*S, y*S) for x, y in a + b[1:]]
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    w = S * 0.135
    # stamp circles along the path (PIL line joints spike on dense polylines)
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]; x1, y1 = pts[i + 1]
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0) / (w * 0.12)))
        for j in range(steps + 1):
            x = x0 + (x1 - x0) * j / steps; y = y0 + (y1 - y0) * j / steps
            md.ellipse([x - w/2, y - w/2, x + w/2, y + w/2], fill=255)
    grad_fill(img, mask)
    d = ImageDraw.Draw(img)
    # start dot (action begins)
    sx, sy = pts[0]
    d.ellipse([sx-S*0.032, sy-S*0.032, sx+S*0.032, sy+S*0.032], fill=(255,255,255,255))
    # approval gate: teal circle + white check at S end, with gate posts
    gx, gy, gr = S * 0.74, S * 0.20, S * 0.135
    for px in (gx - gr * 1.3, gx + gr * 1.3):
        d.rounded_rectangle([px-S*0.024, gy-gr*1.15, px+S*0.024, gy+gr*1.3], radius=S*0.024, fill=PURPLE + (255,))
    d.rounded_rectangle([gx-gr*1.3-S*0.024, gy-gr*1.15, gx+gr*1.3+S*0.024, gy-gr*1.15+S*0.048],
                        radius=S*0.024, fill=PURPLE + (255,))
    d.ellipse([gx-gr, gy-gr, gx+gr, gy+gr], fill=(255,255,255,255))
    d.ellipse([gx-gr*0.88, gy-gr*0.88, gx+gr*0.88, gy+gr*0.88], fill=TEAL + (255,))
    check(d, gx, gy, S * 0.15, (255,255,255,255), S * 0.032)
    # budget gauge bottom-right
    cx, cy, r = S * 0.76, S * 0.82, S * 0.13
    d.arc([cx-r, cy-r, cx+r, cy+r], start=180, end=360, fill=(205,210,228,255), width=int(S*0.045))
    d.arc([cx-r, cy-r, cx+r, cy+r], start=180, end=300, fill=TEAL + (255,), width=int(S*0.045))
    ang = math.radians(300)
    nx, ny = cx + r*0.78*math.cos(ang), cy + r*0.78*math.sin(ang)
    d.line([(cx, cy), (nx, ny)], fill=PURPLE + (255,), width=int(S*0.028))
    d.ellipse([cx-S*0.028, cy-S*0.028, cx+S*0.028, cy+S*0.028], fill=PURPLE + (255,))
    d.text((cx, cy + S*0.075), "BUDGET", font=font(BOLD, S*0.042), fill=GREY + (255,), anchor="mm")
    return img

ICONS = [icon1, icon2, icon3]
NAMES = ["Shield + Once Check", "Agent + Guard Ring", "S + Approval Gate"]
MEANINGS = [
    "Protected action — done once only, duplicate blocked.",
    "AI agent guarded while it pays and messages.",
    "Action passes the approval gate once, budget controlled.",
]

def wordmark(d, cx, y, size):
    f = font(BOLD, size)
    w1 = d.textlength("SafeAction", font=f); w2 = d.textlength(" Agent", font=f)
    x = cx - (w1 + w2) / 2
    d.text((x, y), "SafeAction", font=f, fill=PURPLE, anchor="lm")
    d.text((x + w1, y), " Agent", font=f, fill=TEAL, anchor="lm")

def card(n):
    W, H = 1600 * SS, 1200 * SS
    img = Image.new("RGB", (W, H), LIGHT)
    d = ImageDraw.Draw(img)
    # top gradient bar
    bar = gradient(W, 14 * SS)
    img.paste(bar, (0, 0))
    d = ImageDraw.Draw(img)
    d.text((W/2, 78*SS), f"DIRECTION {n}  —  {NAMES[n-1].upper()}",
           font=font(BOLD, 40*SS), fill=TEAL, anchor="mm")
    icon = ICONS[n-1](620 * SS)
    img.paste(icon, (int(W/2 - 310*SS), int(140*SS)), icon)
    d = ImageDraw.Draw(img)
    wordmark(d, W/2, 845*SS, 104*SS)
    d.text((W/2, 945*SS), "Safe actions for AI agents that touch real business.",
           font=font(REG, 44*SS), fill=GREY, anchor="mm")
    d.text((W/2, 1045*SS), MEANINGS[n-1], font=font(BOLD, 42*SS), fill=DARK, anchor="mm")
    d.text((W/2, 1125*SS), "safeaction-agent.vercel.app  •  pip install safeaction-agent",
           font=font(REG, 34*SS), fill=GREY, anchor="mm")
    return img.resize((1600, 1200), Image.LANCZOS)

def sheet():
    W, H = 2400 * SS, 1050 * SS
    img = Image.new("RGB", (W, H), LIGHT)
    img.paste(gradient(W, 14 * SS), (0, 0))
    d = ImageDraw.Draw(img)
    d.text((W/2, 85*SS), "SafeAction Agent — Logo Directions", font=font(BOLD, 62*SS), fill=PURPLE, anchor="mm")
    d.text((W/2, 155*SS), "Choose one direction — full brand pack + guidelines after your choice",
           font=font(REG, 38*SS), fill=GREY, anchor="mm")
    for i in range(3):
        cx = W * (i + 0.5) / 3
        # white panel
        d.rounded_rectangle([cx-365*SS, 215*SS, cx+365*SS, 985*SS], radius=36*SS,
                            fill=(255,255,255), outline=(225,228,240), width=3*SS)
        icon = ICONS[i](460 * SS)
        img.paste(icon, (int(cx - 230*SS), int(245*SS)), icon)
        d = ImageDraw.Draw(img)
        d.text((cx, 760*SS), f"Direction {i+1}", font=font(BOLD, 52*SS), fill=PURPLE, anchor="mm")
        d.text((cx, 830*SS), NAMES[i], font=font(BOLD, 40*SS), fill=TEAL, anchor="mm")
        # wrap meaning
        words, lines, cur = MEANINGS[i].split(), [], ""
        f = font(REG, 34*SS)
        for wd in words:
            if d.textlength(cur + " " + wd, font=f) > 640*SS:
                lines.append(cur); cur = wd
            else:
                cur = (cur + " " + wd).strip()
        lines.append(cur)
        for j, ln in enumerate(lines):
            d.text((cx, (890 + j*46)*SS), ln, font=f, fill=GREY, anchor="mm")
    return img.resize((2400, 1050), Image.LANCZOS)

if __name__ == "__main__":
    for n in (1, 2, 3):
        card(n).save(os.path.join(OUT, f"direction-{n}.png"))
        ICONS[n-1](1024 * SS).resize((1024, 1024), Image.LANCZOS).save(
            os.path.join(OUT, f"direction-{n}-icon.png"))
        print("direction", n, "done")
    sheet().save(os.path.join(OUT, "directions-sheet.png"))
    print("sheet done")

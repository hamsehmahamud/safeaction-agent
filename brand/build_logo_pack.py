#!/usr/bin/env python3
"""SafeAction Agent — Direction 1 Shield + Once Check: complete logo pack."""
import math, os, sys, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "directions"))
from PIL import Image, ImageDraw, ImageFont
from build_directions import shield_points, check, gradient, grad_fill, font, BOLD, REG, PURPLE, TEAL

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "logo-final")
os.makedirs(OUT, exist_ok=True)
DARK = (23, 18, 51); MUTED = (91, 86, 122); LIGHT = (247, 247, 252)
SS = 3

def icon(S, mode="gradient"):
    """Direction 1 mark. mode: gradient | white | purple"""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ghost = shield_points(S*0.56, S*0.44, S*0.62, S*0.74)
    if mode == "gradient":
        d.line(ghost+[ghost[0]], fill=TEAL+(110,), width=int(S*0.022), joint="curve")
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).polygon(shield_points(S*0.47, S*0.50, S*0.64, S*0.78), fill=255)
        grad_fill(img, mask)
        d = ImageDraw.Draw(img)
        inner = shield_points(S*0.47, S*0.50, S*0.52, S*0.66)
        d.line(inner+[inner[0]], fill=(255,255,255,200), width=int(S*0.016), joint="curve")
        check(d, S*0.47, S*0.48, S*0.42, (255,255,255,255), S*0.085)
        badge, ring, txt = PURPLE+(255,), (255,255,255,255), (255,255,255,255)
    else:
        col = (255,255,255) if mode == "white" else PURPLE
        d.line(ghost+[ghost[0]], fill=col+(110,), width=int(S*0.022), joint="curve")
        d.polygon(shield_points(S*0.47, S*0.50, S*0.64, S*0.78), fill=col+(255,))
        # cut check + inner outline out of the solid shield
        cut = Image.new("L", (S, S), 0); cd = ImageDraw.Draw(cut)
        inner = shield_points(S*0.47, S*0.50, S*0.52, S*0.66)
        cd.line(inner+[inner[0]], fill=255, width=int(S*0.016), joint="curve")
        check(cd, S*0.47, S*0.48, S*0.42, 255, S*0.085)
        alpha = img.split()[3]
        from PIL import ImageChops
        img.putalpha(ImageChops.subtract(alpha, cut))
        d = ImageDraw.Draw(img)
        badge, ring = col+(255,), None
        txt = None  # 1x cut out below
    bx, by, br = S*0.76, S*0.78, S*0.145
    if ring:
        d.ellipse([bx-br, by-br, bx+br, by+br], fill=ring)
        d.ellipse([bx-br*0.88, by-br*0.88, bx+br*0.88, by+br*0.88], fill=badge)
        d.text((bx, by-S*0.008), "1×", font=font(BOLD, S*0.115), fill=txt, anchor="mm")
    else:
        d.ellipse([bx-br*0.92, by-br*0.92, bx+br*0.92, by+br*0.92], fill=badge)
        cut = Image.new("L", (S, S), 0)
        ImageDraw.Draw(cut).text((bx, by-S*0.008), "1×", font=font(BOLD, S*0.115), fill=255, anchor="mm")
        from PIL import ImageChops
        img.putalpha(ImageChops.subtract(img.split()[3], cut))
    return img

def save(img, name):
    img.save(os.path.join(OUT, name)); print(name, img.size)

# --- icons ---
base = icon(1024*SS).resize((1024, 1024), Image.LANCZOS)
for s in (1024, 512, 256, 128, 64, 32):
    save(base.resize((s, s), Image.LANCZOS), f"icon-{s}.png")
save(base.resize((32, 32), Image.LANCZOS), "favicon-32.png")
save(base.resize((16, 16), Image.LANCZOS), "favicon-16.png")
base.save(os.path.join(OUT, "favicon.ico"), sizes=[(16,16),(32,32),(48,48),(64,64)])
print("favicon.ico")
# apple touch: opaque light bg, padded
at = Image.new("RGBA", (180, 180), LIGHT+(255,))
at.alpha_composite(base.resize((160, 160), Image.LANCZOS), (10, 10))
save(at.convert("RGB"), "apple-touch-icon.png")
save(icon(1024*SS, "white").resize((1024,1024), Image.LANCZOS), "icon-mono-white-1024.png")
save(icon(1024*SS, "purple").resize((1024,1024), Image.LANCZOS), "icon-mono-purple-1024.png")

def wordmark(d, x, y, size, main, accent, align="left"):
    f = font(BOLD, size)
    a, b = "SafeAction ", "Agent"
    wa = d.textlength(a, font=f); wb = d.textlength(b, font=f)
    if align == "center": x -= (wa+wb)/2
    d.text((x, y), a, font=f, fill=main)
    d.text((x+wa, y), b, font=f, fill=accent)
    return wa+wb

TAG = "Safe actions for AI agents that touch real business."

def horizontal(name, bg, main, accent, sub, mode="gradient"):
    W, H = 2400, 760
    img = Image.new("RGBA", (W, H), bg+(255,) if bg else (0,0,0,0))
    ic = icon(640*SS, mode).resize((640, 640), Image.LANCZOS)
    img.alpha_composite(ic, (60, 60))
    d = ImageDraw.Draw(img)
    wordmark(d, 760, 235, 150, main, accent)
    d.text((765, 430), TAG, font=font(REG, 52), fill=sub)
    save(img, name)

horizontal("lockup-horizontal-light.png", (255,255,255), DARK, TEAL, MUTED)
horizontal("lockup-horizontal-dark.png", DARK, (255,255,255), TEAL, (205,200,240))
horizontal("lockup-horizontal-mono-white.png", None, (255,255,255), (255,255,255), (255,255,255), "white")
horizontal("lockup-horizontal-mono-purple.png", None, PURPLE, PURPLE, PURPLE, "purple")

def stacked(name, bg, main, accent, sub):
    W, H = 1600, 1500
    img = Image.new("RGBA", (W, H), bg+(255,))
    ic = icon(820*SS).resize((820, 820), Image.LANCZOS)
    img.alpha_composite(ic, ((W-820)//2, 70))
    d = ImageDraw.Draw(img)
    wordmark(d, W/2, 940, 150, main, accent, "center")
    f = font(REG, 54)
    d.text((W/2, 1140), TAG, font=f, fill=sub, anchor="ma")
    d.text((W/2, 1230), "pip install safeaction-agent", font=font(BOLD, 54), fill=accent, anchor="ma")
    save(img, name)

stacked("lockup-stacked-light.png", (255,255,255), DARK, TEAL, MUTED)
stacked("lockup-stacked-dark.png", DARK, (255,255,255), TEAL, (205,200,240))

def social(name, W, H, headline=True):
    img = gradient(W, H, (29,20,80), (10,120,112)).convert("RGBA")
    ic = icon(int(H*0.78)*SS).resize((int(H*0.78), int(H*0.78)), Image.LANCZOS)
    img.alpha_composite(ic, (int(W*0.035), int(H*0.11)))
    d = ImageDraw.Draw(img)
    x = int(W*0.035) + int(H*0.78) + int(W*0.03)
    wordmark(d, x, int(H*0.18), int(H*0.088), (255,255,255), (46,230,214))
    if headline:
        d.text((x, int(H*0.40)), "Your AI agent paid the", font=font(BOLD, int(H*0.068)), fill=(255,255,255))
        d.text((x, int(H*0.50)), "same invoice TWICE.", font=font(BOLD, int(H*0.068)), fill=(46,230,214))
    d.text((x, int(H*0.66)), "pip install safeaction-agent", font=font(BOLD, int(H*0.052)), fill=(255,255,255))
    d.text((x, int(H*0.78)), "safeaction-agent.vercel.app  •  Open Source • MIT", font=font(REG, int(H*0.040)), fill=(205,200,240))
    save(img.convert("RGB"), name)

social("og-image-1200x630.png", 1200, 630)
social("github-social-1280x640.png", 1280, 640)

# avatar on gradient
av = gradient(1024, 1024, (29,20,80), (10,120,112)).convert("RGBA")
av.alpha_composite(base.resize((860, 860), Image.LANCZOS), (82, 82))
save(av.convert("RGB"), "avatar-1024.png")

# banner 1500x500
bn = gradient(1500, 500, (29,20,80), (10,120,112)).convert("RGBA")
bn.alpha_composite(icon(430*SS).resize((430,430), Image.LANCZOS), (70, 35))
d = ImageDraw.Draw(bn)
wordmark(d, 560, 135, 92, (255,255,255), (46,230,214))
d.text((565, 265), TAG, font=font(REG, 38), fill=(220,215,250))
d.text((565, 340), "pip install safeaction-agent  •  safeaction-agent.vercel.app", font=font(BOLD, 36), fill=(46,230,214))
save(bn.convert("RGB"), "banner-1500x500.png")

# --- SVG ---
def pts_str(pts): return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
S = 1024
shield = pts_str(shield_points(S*0.47, S*0.50, S*0.64, S*0.78))
ghost = pts_str(shield_points(S*0.56, S*0.44, S*0.62, S*0.74))
inner = pts_str(shield_points(S*0.47, S*0.50, S*0.52, S*0.66))
cx, cy, s = S*0.47, S*0.48, S*0.42
chk = f"{cx-0.42*s:.1f},{cy+0.02*s:.1f} {cx-0.13*s:.1f},{cy+0.32*s:.1f} {cx+0.45*s:.1f},{cy-0.34*s:.1f}"
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" role="img" aria-label="SafeAction Agent logo">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#30217a"/>
      <stop offset="1" stop-color="#0fb5a8"/>
    </linearGradient>
  </defs>
  <polyline points="{ghost}" fill="none" stroke="#0fb5a8" stroke-opacity="0.43" stroke-width="22" stroke-linejoin="round"/>
  <polygon points="{shield}" fill="url(#g)"/>
  <polyline points="{inner}" fill="none" stroke="#ffffff" stroke-opacity="0.8" stroke-width="16" stroke-linejoin="round"/>
  <polyline points="{chk}" fill="none" stroke="#ffffff" stroke-width="87" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="{S*0.76:.0f}" cy="{S*0.78:.0f}" r="{S*0.145:.0f}" fill="#ffffff"/>
  <circle cx="{S*0.76:.0f}" cy="{S*0.78:.0f}" r="{S*0.145*0.88:.0f}" fill="#30217a"/>
  <text x="{S*0.76:.0f}" y="{S*0.78:.0f}" font-family="Arial, Helvetica, sans-serif" font-size="118" font-weight="bold" fill="#ffffff" text-anchor="middle" dominant-baseline="central">1×</text>
</svg>
'''
open(os.path.join(OUT, "logo.svg"), "w").write(svg)
print("logo.svg")

readme = """# SafeAction Agent — Logo Brand Pack (Direction 1: Shield + Once Check)

Chosen by Hamse Mohamoud Ismail, 2027-01-01. Brand: purple #30217a → teal #0fb5a8. No red, ever.

Meaning: shield = protection · white check = approved / safe · ghost shield = the duplicate, blocked · 1× badge = every real action runs once only.

## Files
- `logo.svg` — vector master (web, docs, print)
- `icon-1024/512/256/128/64/32.png` — transparent icon
- `icon-mono-white-1024.png`, `icon-mono-purple-1024.png` — single-colour icon
- `favicon.ico`, `favicon-32.png`, `favicon-16.png`, `apple-touch-icon.png`
- `lockup-horizontal-light/dark/mono-white/mono-purple.png` — icon + wordmark + tagline
- `lockup-stacked-light/dark.png` — centred lockup
- `og-image-1200x630.png` — website / link previews
- `github-social-1280x640.png` — GitHub repository social preview
- `avatar-1024.png` — profile avatar (gradient)
- `banner-1500x500.png` — profile / page banner

## Usage
- Clear space around the logo: at least the height of the 1× badge on every side.
- Minimum size: icon 24px, horizontal lockup 140px wide.
- Light lockup on white/light, dark lockup on #171233 purple-dark, mono white on photos/gradient.
- Never stretch, recolour, add red, add shadows/outlines, or place on busy backgrounds.
- Tagline: "Safe actions for AI agents that touch real business."
- Website: https://safeaction-agent.vercel.app · GitHub: https://github.com/hamsehmahamud/safeaction-agent
- Built by Xaliye Tech Solution · WhatsApp +252 63 451 2840 / +252 67 228 4444
"""
open(os.path.join(OUT, "README-brand.md"), "w").write(readme)

zip_path = os.path.expanduser("~/workspace/your_files/SafeAction-Agent-Logo-Brand-Pack.zip")
os.makedirs(os.path.dirname(zip_path), exist_ok=True)
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(OUT)):
        z.write(os.path.join(OUT, f), f"SafeAction-Agent-Logo-Brand-Pack/{f}")
print("ZIP", zip_path)

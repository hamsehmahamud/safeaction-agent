#!/usr/bin/env python3
"""SafeAction Agent Brand Guidelines PDF (reportlab)."""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

ROOT = os.path.dirname(os.path.abspath(__file__))
LF = os.path.join(ROOT, "logo-final")
OUT = os.path.join(ROOT, "SafeAction-Agent-Brand-Guidelines.pdf")
W, H = A4
PURPLE = HexColor("#30217a"); TEAL = HexColor("#0fb5a8"); DARK = HexColor("#171233")
MUTED = HexColor("#5b567a"); LIGHT = HexColor("#f7f7fc"); LINE = HexColor("#e4e2f2")
page_no = 0

def footer(c, dark=False):
    global page_no; page_no += 1
    c.setFont("Helvetica", 8); c.setFillColor(HexColor("#cfc9f5") if dark else MUTED)
    c.drawString(18*mm, 12*mm, "SafeAction Agent — Brand Guidelines v1.0")
    c.drawRightString(W-18*mm, 12*mm, str(page_no))

def bg(c, color):
    c.setFillColor(color); c.rect(0, 0, W, H, stroke=0, fill=1)

def title(c, text, sub=None):
    c.setFillColor(PURPLE); c.setFont("Helvetica-Bold", 26)
    c.drawString(18*mm, H-28*mm, text)
    c.setFillColor(TEAL); c.rect(18*mm, H-32*mm, 22*mm, 1.6*mm, stroke=0, fill=1)
    y = H-42*mm
    if sub:
        c.setFillColor(MUTED); c.setFont("Helvetica", 11.5)
        for line in wrap(sub, 92):
            c.drawString(18*mm, y, line); y -= 6*mm
        y -= 4*mm
    return y

def wrap(text, n):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n: lines.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    if cur: lines.append(cur)
    return lines

def body(c, y, text, size=11, color=DARK, leading=6.2*mm, bold=False):
    c.setFillColor(color); c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    for para in text.split("\n"):
        if not para: y -= leading*0.6; continue
        for line in wrap(para, 96):
            c.drawString(18*mm, y, line); y -= leading
    return y

def bullets(c, y, items, size=11):
    for it in items:
        c.setFillColor(TEAL); c.setFont("Helvetica-Bold", size)
        c.drawString(18*mm, y, "•")
        c.setFillColor(DARK); c.setFont("Helvetica", size)
        lines = wrap(it, 90)
        c.drawString(24*mm, y, lines[0]); y -= 6.2*mm
        for line in lines[1:]:
            c.drawString(24*mm, y, line); y -= 6.2*mm
        y -= 1.5*mm
    return y

def img(c, path, x, y_top, w):
    from PIL import Image as PILImage
    iw, ih = PILImage.open(path).size
    h = w * ih / iw
    c.drawImage(ImageReader(path), x, y_top-h, width=w, height=h, mask="auto")
    return y_top - h

c = canvas.Canvas(OUT, pagesize=A4)
c.setTitle("SafeAction Agent — Brand Guidelines")
c.setAuthor("Hamse Mohamoud Ismail / Xaliye Tech Solution")

# 1 Cover
bg(c, DARK)
img(c, f"{LF}/icon-512.png", W/2-38*mm, H-45*mm, 76*mm)
c.setFillColor(white); c.setFont("Helvetica-Bold", 34)
c.drawCentredString(W/2, H-145*mm, "SafeAction Agent")
c.setFillColor(TEAL); c.setFont("Helvetica-Bold", 16)
c.drawCentredString(W/2, H-157*mm, "BRAND GUIDELINES")
c.setFillColor(HexColor("#cfc9f5")); c.setFont("Helvetica", 12)
c.drawCentredString(W/2, H-170*mm, "Safe actions for AI agents that touch real business.")
c.drawCentredString(W/2, H-180*mm, "Direction 1 — Shield + Once Check  •  Version 1.0  •  2027")
c.setFont("Helvetica", 10)
c.drawCentredString(W/2, 28*mm, "Built by Xaliye Tech Solution  •  safeaction-agent.vercel.app")
footer(c, dark=True); c.showPage()

# 2 Contents / intro
bg(c, white); y = title(c, "About this brand",
    "SafeAction Agent is an open-source Python library that guards AI agents when they touch real business: payments, WhatsApp messages, orders and deletes. The brand must say one thing at first sight — every real action is protected, and it happens once only.")
y = body(c, y, "This document is the single source of truth for the logo, colours, typography and usage across the website, GitHub, PyPI, posters, Reels and TikTok. If a design breaks a rule here, the design changes — not the rule.", color=MUTED)
y -= 6*mm; y = body(c, y, "Contents", bold=True, size=13)
y = bullets(c, y-2*mm, ["1  Logo meaning and story", "2  Logo versions", "3  Clear space and minimum size",
    "4  Colours", "5  Typography", "6  Do and don't", "7  Icon, favicon and social",
    "8  Website, poster and video usage", "9  Voice and tagline", "10  Contacts and files"])
footer(c); c.showPage()

# 3 Meaning
bg(c, white); y = title(c, "1 · Logo meaning",
    "Direction 1 — Shield + Once Check, chosen by Hamse Mohamoud Ismail on 1 January 2027. Every part of the mark carries a job the library actually does.")
y = img(c, f"{LF}/icon-512.png", W/2-32*mm, y, 64*mm) - 8*mm
y = bullets(c, y, [
    "Shield — protection. The guard that stands between the AI agent and the customer's money.",
    "White check — approved and safe. The action passed the guard: budget, loop, secret and approval checks.",
    "Ghost shield behind — the duplicate. The second payment, the fifth WhatsApp receipt: visible, but blocked behind the real shield.",
    "1× badge — once only. Idempotency in one symbol: invoice INV0001 is paid exactly one time, even after timeouts, retries and restarts.",
    "Purple to teal gradient — Xaliye Tech Solution family colours, trust moving into action."])
footer(c); c.showPage()

# 4 Versions light
bg(c, white); y = title(c, "2 · Logo versions — light",
    "Use the horizontal lockup as the default everywhere there is width: website header, README, documents, posters.")
y = img(c, f"{LF}/lockup-horizontal-light.png", 18*mm, y, 174*mm) - 10*mm
y = body(c, y, "Horizontal lockup, light background (lockup-horizontal-light.png)", color=MUTED, size=10)
y -= 8*mm
y = img(c, f"{LF}/lockup-stacked-light.png", W/2-42*mm, y, 84*mm) - 6*mm
y = body(c, y, "Stacked lockup for square spaces: covers, slides, app screens.", color=MUTED, size=10)
footer(c); c.showPage()

# 5 Versions dark
bg(c, white); y = title(c, "2 · Logo versions — dark",
    "On the deep purple brand background (#171233) or the purple-to-teal gradient, always use the dark lockup so the wordmark stays white and readable.")
c.setFillColor(DARK); c.roundRect(14*mm, y-62*mm, 182*mm, 58*mm, 4*mm, stroke=0, fill=1)
img(c, f"{LF}/lockup-horizontal-dark.png", 20*mm, y-4*mm, 170*mm)
y -= 74*mm
y = img(c, f"{LF}/avatar-1024.png", 18*mm, y, 52*mm)
c.setFillColor(DARK); c.setFont("Helvetica", 11)
for i, line in enumerate(wrap("Avatar on gradient for GitHub, TikTok, Facebook and LinkedIn profiles. The shield stays centred with safe padding so platform circle crops never cut the 1× badge.", 58)):
    c.drawString(78*mm, y+44*mm-i*6*mm, line)
footer(c); c.showPage()

# 6 Mono
bg(c, white); y = title(c, "2 · Logo versions — mono",
    "Single-colour versions for stamps, print, engraving, watermarks and partner pages where the gradient cannot be used.")
c.setFillColor(DARK); c.roundRect(14*mm, y-58*mm, 88*mm, 54*mm, 4*mm, stroke=0, fill=1)
img(c, f"{LF}/lockup-horizontal-mono-white.png", 17*mm, y-6*mm, 82*mm)
c.setStrokeColor(LINE); c.roundRect(108*mm, y-58*mm, 88*mm, 54*mm, 4*mm, stroke=1, fill=0)
img(c, f"{LF}/lockup-horizontal-mono-purple.png", 111*mm, y-6*mm, 82*mm)
y -= 70*mm
y = bullets(c, y, ["Mono white only on dark purple, gradient or photography with a dark overlay.",
    "Mono purple only on white or very light backgrounds.",
    "Never mono teal, never mono black on purple, and never any red version — red does not exist in this brand."])
footer(c); c.showPage()

# 7 Clear space
bg(c, white); y = title(c, "3 · Clear space and minimum size",
    "The logo needs room to breathe. Keep clear space on every side equal to the height of the 1× badge (shown as x). Nothing — text, edges, other logos — enters that space.")
x0, y0, bw, bh = 30*mm, y-78*mm, 150*mm, 72*mm
c.setStrokeColor(TEAL); c.setDash(3, 3); c.roundRect(x0, y0, bw, bh, 3*mm, stroke=1, fill=0); c.setDash()
img(c, f"{LF}/lockup-horizontal-light.png", x0+14*mm, y0+bh-8*mm, bw-28*mm)
c.setFillColor(TEAL); c.setFont("Helvetica-Bold", 12)
c.drawString(x0+4*mm, y0+bh-9*mm, "x"); c.drawString(x0+bw-8*mm, y0+4*mm, "x")
y = y0 - 12*mm
y = bullets(c, y, ["Minimum icon size: 24 px on screen, 8 mm in print. Below that use the favicon files, which are drawn for tiny sizes.",
    "Minimum horizontal lockup width: 140 px on screen, 35 mm in print.",
    "Never place the logo closer than x to a page edge, photo edge or another brand mark."])
footer(c); c.showPage()

# 8 Colours
bg(c, white); y = title(c, "4 · Colours",
    "Two brand colours carry the whole identity. Everything else is a neutral that supports them. The signature gradient runs purple (top-left) to teal (bottom-right).")
colors = [("Brand Purple", "#30217a", "48 · 33 · 122", "Shield start, headings, primary buttons"),
          ("Brand Teal", "#0fb5a8", "15 · 181 · 168", "Shield end, checks, links, success"),
          ("Deep Purple", "#171233", "23 · 18 · 51", "Dark backgrounds, footer, terminal"),
          ("Ink", "#171233", "23 · 18 · 51", "Body text on light"),
          ("Muted", "#5b567a", "91 · 86 · 122", "Secondary text, captions"),
          ("Light", "#f7f7fc", "247 · 247 · 252", "Page background, cards on white"),
          ("Line", "#e4e2f2", "228 · 226 · 242", "Borders, dividers")]
for name, hexv, rgb, use in colors:
    c.setFillColor(HexColor(hexv)); c.roundRect(18*mm, y-13*mm, 26*mm, 13*mm, 2*mm, stroke=0, fill=1)
    c.setFillColor(DARK); c.setFont("Helvetica-Bold", 11.5); c.drawString(50*mm, y-5*mm, name)
    c.setFont("Helvetica", 10.5); c.setFillColor(MUTED)
    c.drawString(50*mm, y-10.5*mm, f"{hexv}   RGB {rgb}   —   {use}")
    y -= 19*mm
y = body(c, y-2*mm, "No red anywhere in SafeAction Agent material — not for warnings, arrows, highlights or sale badges. Warnings use deep purple with a teal marker.", bold=True)
footer(c); c.showPage()

# 9 Typography
bg(c, white); y = title(c, "5 · Typography",
    "Clean, developer-friendly type. The wordmark is a bold sans; SafeAction in ink or white, Agent always in teal.")
y = body(c, y, "SafeAction Agent", bold=True, size=30)
y = body(c, y, "Headings — bold sans (Inter, Noto Sans Bold or system sans), tight line height.", color=MUTED)
y -= 4*mm
y = body(c, y, "Safe actions for AI agents that touch real business. Body text is a regular sans at 16–18 px on web, line height 1.6, ink on light or soft lavender-white on deep purple.")
y -= 4*mm
c.setFillColor(DARK); c.roundRect(18*mm, y-20*mm, 174*mm, 18*mm, 3*mm, stroke=0, fill=1)
c.setFillColor(HexColor("#a7f3ec")); c.setFont("Courier-Bold", 13)
c.drawString(24*mm, y-12*mm, "$ pip install safeaction-agent")
y -= 30*mm
y = bullets(c, y, ["Code and commands: monospace (JetBrains Mono, ui-monospace, Consolas), teal on deep purple.",
    "Never letterspace the wordmark, never italicise it, never retype it in another font for official material — use the lockup files.",
    "Somali captions on posters and videos: bold sans, large, white with deep-purple backing for phone readability."])
footer(c); c.showPage()

# 10 Do
bg(c, white); y = title(c, "6 · Do",
    "The logo is a promise: protected, approved, once only. Keep it exactly as drawn so developers recognise it instantly.")
y = img(c, f"{LF}/icon-256.png", W/2-26*mm, y, 52*mm) - 8*mm
y = bullets(c, y, ["Use the supplied SVG or PNG files at their natural proportions.",
    "Put the dark lockup on deep purple or gradient; light lockup on white or light grey.",
    "Keep the 1× badge attached — it is part of the mark, not a decoration.",
    "Pair the logo with the tagline and the pip install command in launch material.",
    "Give the logo its clear space, especially next to GitHub, PyPI or partner logos."])
footer(c); c.showPage()

# 11 Don't
bg(c, white); y = title(c, "6 · Don't",
    "These break recognition and trust. None of them are allowed, even for a quick post.")
y = bullets(c, y, ["Do not stretch, squash, rotate or crop the shield or badge.",
    "Do not recolour: no red, orange, gold or rainbow versions, and no teal-only shield.",
    "Do not add shadows, outlines, glows, bevels or 3D effects to the flat mark (the 3D logo animation intro is a separate approved asset).",
    "Do not place the logo on busy photos or low-contrast backgrounds.",
    "Do not redraw the check, move the badge, or separate SafeAction and Agent onto different lines in the horizontal lockup.",
    "Do not use the ghost shield alone, and do not add a second check — twice is exactly what this brand prevents."])
y -= 6*mm
y = body(c, y, "If a platform forces a circle crop, use avatar-1024.png — it is padded for that crop.", color=MUTED)
footer(c); c.showPage()

# 12 Icon/favicon/social
bg(c, white); y = title(c, "7 · Icon, favicon and social",
    "One mark everywhere, sized for the surface. Consistency is how a new open-source project becomes recognisable worldwide.")
y = img(c, f"{LF}/banner-1500x500.png", 18*mm, y, 174*mm) - 8*mm
y = bullets(c, y, ["Website favicon: favicon.ico + favicon-32/16.png; Apple devices: apple-touch-icon.png (180×180).",
    "Link previews: og-image-1200x630.png. GitHub repository social preview: github-social-1280x640.png.",
    "Profile avatar: avatar-1024.png on every platform — same image, no per-platform variants.",
    "Banners: banner-1500x500.png; keep the shield and wordmark inside the centre safe area."])
footer(c); c.showPage()

# 13 Website usage
bg(c, white); y = title(c, "8 · Website usage",
    "safeaction-agent.vercel.app is the brand home: dark developer hero, live GitHub and PyPI numbers, working terminal, collaboration section.")
y = bullets(c, y, ["Header: icon + wordmark left, navigation right, sticky, light or deep-purple bar.",
    "Hero: large shield, badge line OPEN SOURCE • MIT • PYTHON 3.9+, hook headline, copyable pip install command.",
    "Buttons: teal primary (dark text), ghost outline secondary on dark; purple primary on light.",
    "Cards: white or deep-purple panels, 18 px radius, line-colour borders, soft purple shadow.",
    "Live data is always real — stars, forks, contributors, issues and downloads come from the GitHub and PyPI APIs; if a source is warming up, say so honestly instead of inventing a number.",
    "Mobile first: everything readable and tappable on a phone, no horizontal scrolling."])
footer(c); c.showPage()

# 14 Poster/video
bg(c, white); y = title(c, "8 · Poster and video usage",
    "Launch posters and Reels follow the same system as the other Xaliye brands, in SafeAction purple and teal.")
y = bullets(c, y, ["Hook first: “Your AI agent paid the same invoice TWICE.” — then the guard, then pip install.",
    "Unique image and unique text on every post; rotate topics (budget, loops, secrets, duplicates, approval, daily limits).",
    "Videos: multi-scene real motion — terminal typing, code, demo output, features, end card with logo, links and WhatsApp numbers.",
    "Large Somali or English captions, no voiceover, a different viral Somali song from the TikTok library on every video — attached for real, never claimed when silent.",
    "No red arrows, rectangles or highlights; teal tap ripple only. Main Admin never appears in advertising.",
    "End card always: shield, SafeAction Agent, pip install safeaction-agent, GitHub + PyPI, Xaliye Tech Solution, WhatsApp numbers."])
footer(c); c.showPage()

# 15 Voice
bg(c, white); y = title(c, "9 · Voice and tagline",
    "Plain, honest, developer-to-developer. We show the expensive mistake, then the guard that stops it — with real numbers and real output.")
y = body(c, y, "Tagline (exact):", bold=True)
y = body(c, y, "“Safe actions for AI agents that touch real business.”", size=14)
y -= 4*mm; y = body(c, y, "Hook (exact):", bold=True)
y = body(c, y, "“Your AI agent paid the same invoice TWICE.”", size=14)
y -= 4*mm
y = bullets(c, y, ["Say what the library does and its honest limits — it cannot force an external provider to be exactly-once; pass the same idempotency key to providers that support it.",
    "Never promise profit, acceptance or guaranteed safety. Pattern scanning is a safety net, not a guarantee.",
    "English for worldwide developers; short Somali lines are welcome on Facebook and TikTok for the home audience."])
footer(c); c.showPage()

# 16 Contacts/files
bg(c, DARK)
img(c, f"{LF}/icon-512.png", W/2-28*mm, H-38*mm, 56*mm)
c.setFillColor(white); c.setFont("Helvetica-Bold", 22)
c.drawCentredString(W/2, H-112*mm, "10 · Contacts and files")
lines = ["Website — safeaction-agent.vercel.app",
         "GitHub — github.com/hamsehmahamud/safeaction-agent",
         "PyPI — pypi.org/project/safeaction-agent",
         "Install — pip install safeaction-agent",
         "Built by Xaliye Tech Solution — xaliye-tech-solution.vercel.app",
         "WhatsApp — +252 63 451 2840 / +252 67 228 4444",
         "",
         "Logo pack: SafeAction-Agent-Logo-Brand-Pack.zip",
         "SVG master, icon sizes, favicons, lockups, OG, avatar, banner.",
         "Free • Open Source • MIT • Worldwide"]
c.setFont("Helvetica", 11.5); c.setFillColor(HexColor("#cfc9f5"))
yy = H-128*mm
for line in lines:
    c.drawCentredString(W/2, yy, line); yy -= 8*mm
footer(c, dark=True); c.showPage()

c.save()
print("PDF", OUT, "pages", page_no)

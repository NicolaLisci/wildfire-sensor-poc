#!/usr/bin/env python3
"""Build the README visuals.

Hero and showcase are SVG layouts over real app screenshots (docs/images/readme/source/shots),
rendered to PNG at 2x with headless Chrome because GitHub does not load images referenced from
inside an SVG. The fire-history chart and the pipeline are pure SVG, drawn from the data.
    python3 docs/tools/readme-art.py
"""
import csv
import functools
import http.server
import subprocess
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs' / 'images' / 'readme'
SRC = OUT / 'source'
CHROME = next(Path.home().glob('Library/Caches/ms-playwright/chromium-*/chrome-mac*/*.app/Contents/MacOS/*'), None) \
    or Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
FONT = 'font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif"'
MONO = 'font-family="ui-monospace, SFMono-Regular, Menlo, monospace"'
INK, PAPER, GREEN, EMBER, SMOKE, MUTED = '#141c18', '#f4f1ea', '#1d5e4c', '#e8692c', '#7d6fa8', '#6b6a61'


def crop(shot, sx, sy, sw, sh, x, y, w, rx=18, iw=1440, ih=900, shadow=True):
    """Show the CSS-pixel region (sx, sy, sw, sh) of a screenshot as a rounded card w wide at (x, y)."""
    k, cid = w / sw, f'c{abs(hash((shot, x, y))) % 10**6}'
    h = sh * k
    s = [f'<rect x="{x + 5:.1f}" y="{y + 12:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="#000" fill-opacity=".22"/>'] if shadow else []
    s += [f'<clipPath id="{cid}"><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}"/></clipPath>',
          f'<image href="shots/{shot}.jpg" x="{x - sx * k:.1f}" y="{y - sy * k:.1f}" width="{iw * k:.1f}" height="{ih * k:.1f}" clip-path="url(#{cid})"/>']
    return '\n'.join(s), h


def pin(cx, cy, n, r=17, size=17):
    """The motif: the app's numbered sensor marker."""
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" stroke="#1b1f1d" stroke-width="3"/>'
            f'<text x="{cx}" y="{cy + size * .36:.1f}" font-size="{size}" font-weight="800" fill="#1b1f1d" text-anchor="middle">{n}</text>')


# ------------------------------------------------------------------ hero
W, H = 1200, 600
map_card, _ = crop('single', 240, 214, 600, 552, 600, 48, 548, rx=24)
alert_card, _ = crop('single', 1090, 401, 340, 159, 806, 398, 360, rx=14)
hero = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d" {FONT}>
<title id="t">Wildfire Sensor PoC</title>
<desc id="d">Low-cost smoke sensors for Sardinia. A simulated fire near Sibiri: its smoke plume reaches sensor 1, which raises the alert after 2 minutes.</desc>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1d2a23"/><stop offset="1" stop-color="{INK}"/></linearGradient>
<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{EMBER}" stop-opacity=".35"/><stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient></defs>
<rect width="{W}" height="{H}" rx="28" fill="url(#bg)"/>
<circle cx="300" cy="300" r="250" fill="none" stroke="#fff" stroke-opacity=".07" stroke-width="3" stroke-dasharray="14 10"/>
<circle cx="780" cy="300" r="120" fill="url(#glow)"/>
{map_card}
{alert_card}
<text x="64" y="104" font-size="17" font-weight="600" fill="#f0a36f" letter-spacing="3" {MONO}>SARDINIA · SMOKE SENSORS · LORA</text>
<text x="60" y="196" font-size="86" font-weight="800" fill="#fbf8ef" letter-spacing="-3">Wildfire</text>
<text x="60" y="282" font-size="86" font-weight="800" fill="#fbf8ef" letter-spacing="-3">Sensor PoC</text>
<text x="64" y="340" font-size="28" font-weight="500" fill="#dfe7e0">Smell the smoke before</text>
<text x="64" y="376" font-size="28" font-weight="500" fill="#dfe7e0">the fire gets big.</text>
<text x="62" y="472" font-size="60" font-weight="800" fill="{EMBER}" letter-spacing="-2">0.4%</text>
<text x="222" y="448" font-size="20" fill="#e8ece6">of Sardinian fires burn</text>
<text x="222" y="474" font-size="20" fill="#e8ece6"><tspan font-weight="700">45.2%</tspan> of the land.</text>
<text x="64" y="540" font-size="17" fill="#9fb0a6" {MONO}>simulator · fire data · field prototype</text>
</svg>
'''

# ------------------------------------------------------------------ showcase
SW, SH = 1200, 500
details, _ = crop('details', 12, 365, 1056, 520, 40, 72, 640, rx=16)
phone_card, _ = crop('phone', 0, 0, 390, 844, 716, 40, 166, rx=22, iw=390, ih=844)
node_card, _ = crop('node3d', 0, 0, 612, 649, 914, 70, 250, rx=16, iw=612, ih=649)
label = lambda x, y, a, b: (f'<text x="{x}" y="{y}" font-size="20" font-weight="700" fill="{INK}" text-anchor="middle">{a}</text>'
                            f'<text x="{x}" y="{y + 26}" font-size="18" fill="{MUTED}" text-anchor="middle">{b}</text>')
show = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SW} {SH}" width="{SW}" height="{SH}" role="img" aria-labelledby="t d" {FONT}>
<title id="t">The simulator</title>
<desc id="d">Three real views: the result panel with confidence interval and why fires were missed, the phone layout, and the sensor node exploded in 3D.</desc>
<rect width="{SW}" height="{SH}" rx="28" fill="{PAPER}"/>
{details}
{phone_card}
{node_card}
{label(360, 440, "A verdict, not a guess", "confidence interval · why fires were missed")}
{label(799, 440, "On a phone", "same three steps")}
{label(1039, 440, "The node in 3D", "parts, cost, exploded")}
</svg>
'''

# ------------------------------------------------------------------ fire history chart (pure SVG)
rows = list(csv.DictReader(open(ROOT / 'data' / 'sardinia-wildfires-1998-2023-prai.csv')))
years, ha = [int(r['year']) for r in rows], [float(r['total_ha']) for r in rows]
CW, CH, x0, x1, base, top = 1200, 500, 72, 740, 400, 150
step, peak = (x1 - x0) / len(years), max(ha)
called = {2007, 2009, 2021}
bars = []
for i, (yr, v) in enumerate(zip(years, ha)):
    h, x = v / peak * (base - top), x0 + i * step
    bars.append(f'<rect x="{x + 3:.1f}" y="{base - h:.1f}" width="{step - 6:.1f}" height="{h:.1f}" rx="3" fill="{EMBER if yr in called else GREEN}" fill-opacity="{1 if yr in called else .55}"/>')
    if yr in called:
        lx = x + step / 2 + {2007: -12, 2009: 12}.get(yr, 0)  # keep the two adjacent callouts apart
        bars.append(f'<text x="{lx:.1f}" y="{base - h - 30:.1f}" font-size="18" font-weight="700" fill="{INK}" text-anchor="middle">{yr}</text>'
                    f'<text x="{lx:.1f}" y="{base - h - 10:.1f}" font-size="16" fill="{MUTED}" text-anchor="middle">{v / 1000:.0f}k ha</text>')
    if yr % 5 == 0:
        bars.append(f'<text x="{x + step / 2:.1f}" y="{base + 28}" font-size="18" fill="{MUTED}" text-anchor="middle">{yr}</text>')
share = lambda y, name, part, lab: (f'<text x="800" y="{y - 12}" font-size="20" font-weight="600" fill="{INK}">{name}</text>'
                                    f'<rect x="800" y="{y}" width="336" height="30" rx="6" fill="{GREEN}" fill-opacity=".22"/>'
                                    f'<rect x="800" y="{y}" width="{max(336 * part, 4):.1f}" height="30" rx="6" fill="{EMBER}"/>'
                                    f'<text x="{800 + max(336 * part, 4) + 10:.1f}" y="{y + 22}" font-size="20" font-weight="800" fill="{EMBER}">{lab}</text>')
chart = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CW} {CH}" width="{CW}" height="{CH}" role="img" aria-labelledby="t d" {FONT}>
<title id="t">26 years of wildfire in Sardinia</title>
<desc id="d">Burned area per year in Sardinia, 1998-2023, peaking in 2009, 2007 and 2021. Fires of 200 ha or more are 0.4% of events and 45.2% of burned area (2000-2023).</desc>
<rect width="{CW}" height="{CH}" rx="28" fill="#fffdf8"/>
<text x="72" y="70" font-size="34" font-weight="800" fill="{INK}">26 years of fire in Sardinia</text>
<text x="72" y="104" font-size="19" fill="{MUTED}">Burned area per year, fires of at least 0.1 ha</text>
<line x1="{x0}" y1="{base}" x2="{x1}" y2="{base}" stroke="{INK}" stroke-opacity=".25" stroke-width="2"/>
{''.join(bars)}
<line x1="772" y1="70" x2="772" y2="430" stroke="{INK}" stroke-opacity=".1" stroke-width="2"/>
<text x="800" y="96" font-size="22" font-weight="700" fill="{INK}">The damage hides in the tail</text>
<text x="800" y="124" font-size="18" fill="{MUTED}">Fires of 200 ha or more, 2000-2023</text>
{share(200, "Share of fires", .004, "0.4%")}
{share(300, "Share of burned area", .452, "45.2%")}
<text x="800" y="382" font-size="18" fill="{INK}">Shave minutes off detection</text>
<text x="800" y="406" font-size="18" fill="{INK}">for the few that can run.</text>
<text x="72" y="470" font-size="16" fill="{MUTED}">Source: Regione Sardegna, PRAI 2023-2025 rev. 2024, Annex 5 · data/sardinia-wildfires-1998-2023-prai.csv</text>
</svg>
'''

# ------------------------------------------------------------------ pipeline (pure SVG)
steps = [('Ignition', 'anywhere, or', 'near roads'), ('Fire + smoke', 'spread and a', 'ground plume'),
         ('Sensor', 'PMS5003 + BME688', 'lag and noise'), ('LoRa', 'terrain loss to', 'the gateway'),
         ('Alert', 'first node over', 'the threshold'), ('Verdict', 'share in time,', 'CI and cost')]
PW, PH, px0, pstep = 1200, 300, 112, 195
pipe = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PW} {PH}" width="{PW}" height="{PH}" role="img" aria-labelledby="t d" {FONT}>',
        '<title id="t">One simulated fire, end to end</title>',
        '<desc id="d">Each Monte Carlo scenario goes through six steps: ignition, fire and smoke plume, sensor response, LoRa delivery, alert, and the verdict over thousands of fires.</desc>',
        f'<rect width="{PW}" height="{PH}" rx="28" fill="{PAPER}"/>',
        f'<text x="64" y="62" font-size="24" font-weight="800" fill="{INK}">One simulated fire, end to end</text>',
        f'<text x="1136" y="62" font-size="18" fill="{MUTED}" text-anchor="end" {MONO}>× thousands of fires</text>',
        f'<line x1="{px0}" y1="140" x2="{px0 + pstep * 5}" y2="140" stroke="{GREEN}" stroke-width="3" stroke-dasharray="10 8"/>']
for i, (a, b, c) in enumerate(steps):
    cx = px0 + i * pstep
    pipe.append(f'<circle cx="{cx}" cy="140" r="40" fill="{EMBER if i == 1 else "#fff"}" fill-opacity="{.18 if i == 1 else 1}"/>')
    pipe.append(pin(cx, 140, i + 1, r=24, size=22))
    pipe.append(f'<text x="{cx}" y="214" font-size="22" font-weight="700" fill="{INK}" text-anchor="middle">{a}</text>'
                f'<text x="{cx}" y="242" font-size="18" fill="{MUTED}" text-anchor="middle">{b}</text>'
                f'<text x="{cx}" y="266" font-size="18" fill="{MUTED}" text-anchor="middle">{c}</text>')
pipe.append('</svg>')

SRC.mkdir(parents=True, exist_ok=True)
(SRC / 'hero.svg').write_text(hero)
(SRC / 'showcase.svg').write_text(show)
(OUT / 'fire-history.svg').write_text(chart)
(OUT / 'pipeline.svg').write_text('\n'.join(pipe) + '\n')


# ------------------------------------------------------------------ render
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(SRC)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
for name, (w, h) in (('hero', (W, H)), ('showcase', (SW, SH))):
    png = OUT / f'{name}.png'
    subprocess.run([str(CHROME), '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=2',
                    f'--window-size={w},{h}', f'--screenshot={png}', '--default-background-color=00000000',
                    f'http://127.0.0.1:{srv.server_address[1]}/{name}.svg'], check=True, capture_output=True)
    print(png.relative_to(ROOT), f'{png.stat().st_size // 1024} KB')
srv.shutdown()

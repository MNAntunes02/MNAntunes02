#!/usr/bin/env python3
"""
github-squares — gera um README de perfil do GitHub feito de quadradinhos.

Lê config.json, busca seus números reais no GitHub (se houver token) e escreve:
  assets/*.svg  (cada card em versão dark e light, animado)
  README.md     (o README do perfil, já montado)

Uso:
  python scripts/build.py            # normal
  python scripts/build.py --static   # sem animação (útil para conferir)
"""
import datetime as dt
import hashlib
import json
import math
import os
import random
import sys
import unicodedata
import urllib.request
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
STATIC = "--static" in sys.argv

W = 840  # largura dos cards principais
FONT = "'JetBrains Mono','SFMono-Regular',ui-monospace,Menlo,Consolas,'Liberation Mono',monospace"
CYCLE = 10.0  # segundos: monta, segura, apaga, monta de novo

PALETTES = {
    "vermelho": {
        "dark": {"red": "#ff2d2d", "lv": ["#1a1012", "#4c1015", "#8a141b", "#cf1d25", "#ff3b3b"],
                 "alt": ["#ff3b3b", "#e8e8e8", "#ff8f8f", "#9a1a20", "#55555c"]},
        "light": {"red": "#cf222e", "lv": ["#f2eded", "#ffc4c4", "#ff8585", "#e5383b", "#a8101a"],
                  "alt": ["#d1242f", "#2b2b2b", "#ff8585", "#8a0f17", "#b0b0b8"]},
    },
    "verde": {
        "dark": {"red": "#39d353", "lv": ["#0f1a13", "#0e4429", "#006d32", "#26a641", "#39d353"],
                 "alt": ["#39d353", "#e8e8e8", "#9be9a8", "#0e6b30", "#55555c"]},
        "light": {"red": "#1a7f37", "lv": ["#ebf0ec", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
                  "alt": ["#2da44e", "#2b2b2b", "#9be9a8", "#116329", "#b0b0b8"]},
    },
    "azul": {
        "dark": {"red": "#3b9dff", "lv": ["#0f141c", "#0c2d5a", "#11508f", "#1f7ae0", "#58a6ff"],
                 "alt": ["#58a6ff", "#e8e8e8", "#a5d0ff", "#11508f", "#55555c"]},
        "light": {"red": "#0969da", "lv": ["#ebeff4", "#b6d7ff", "#6cb1ff", "#2f81f7", "#0a4fa8"],
                  "alt": ["#0969da", "#2b2b2b", "#6cb1ff", "#0a3f86", "#b0b0b8"]},
    },
    "roxo": {
        "dark": {"red": "#b57bff", "lv": ["#16111d", "#3a1d66", "#5b2ba3", "#8a4fe0", "#b57bff"],
                 "alt": ["#b57bff", "#e8e8e8", "#d9b8ff", "#5b2ba3", "#55555c"]},
        "light": {"red": "#8250df", "lv": ["#f0ecf5", "#d8c2ff", "#b08cf5", "#8250df", "#5a2fb0"],
                  "alt": ["#8250df", "#2b2b2b", "#b08cf5", "#4b2391", "#b0b0b8"]},
    },
}

THEMES = {
    "dark": {"bg": "#000000", "border": "#1f1f23", "text": "#e6e6e6", "muted": "#7d7d85", "dim": "#3a3a40"},
    "light": {"bg": "#ffffff", "border": "#d0d7de", "text": "#1f2328", "muted": "#656d76", "dim": "#d0d7de"},
}


def set_palette(name):
    pal = PALETTES.get(name, PALETTES["vermelho"])
    for th in THEMES:
        THEMES[th].update(pal[th])


MONTHS = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

# ---------------------------------------------------------------- fonte 5x7
GLYPHS = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": ["....."] * 7,
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".....", "..#.."],
    "_": [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
    ">": ["#....", ".#...", "..#..", "...#.", "..#..", ".#...", "#...."],
    "<": ["....#", "...#.", "..#..", ".#...", "..#..", "...#.", "....#"],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "@": [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".####"],
    "#": [".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    ",": [".....", ".....", ".....", ".....", ".##..", "..#..", ".#..."],
}


def plain(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def dot_text(text):
    """Retorna lista de (col, row) acesas para o texto na fonte 5x7."""
    cells, x = [], 0
    for ch in plain(text).upper():
        g = GLYPHS.get(ch, GLYPHS[" "])
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == "#":
                    cells.append((x + c, r))
        x += 6
    return cells, max(x - 1, 1)


# ---------------------------------------------------------------- helpers SVG
def css(theme):
    t = THEMES[theme]
    anim = "" if STATIC else f"""
.s{{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop {CYCLE}s infinite both}}
.t{{opacity:0;animation:fade {CYCLE}s infinite both}}
@keyframes pop{{0%{{opacity:0;transform:scale(.15)}}5%{{opacity:1;transform:scale(1.15)}}7%,84%{{opacity:1;transform:scale(1)}}92%,100%{{opacity:0;transform:scale(.15)}}}}
@keyframes fade{{0%{{opacity:0}}6%,86%{{opacity:1}}93%,100%{{opacity:0}}}}
.cur{{animation:blink 1s steps(1) infinite}}\n.led{{animation:glow 2.4s ease-in-out infinite}}\n@keyframes glow{{50%{{opacity:.45}}}}
@keyframes blink{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.s,.t,.cur,.led{{animation:none;opacity:1;transform:none}}}}"""
    lv = "".join(f".l{i}{{fill:{c}}}" for i, c in enumerate(t["lv"]))
    alt = "".join(f".a{i}{{fill:{c}}}" for i, c in enumerate(t["alt"]))
    return f"""<style>
text{{font-family:{FONT};fill:{t['text']}}}
.m{{fill:{t['muted']}}}.r{{fill:{t['red']}}}.dim{{fill:{t['dim']}}}
.b{{font-weight:700}}
.u{{fill:{t['lv'][1]};opacity:.35}}
{lv}{alt}{anim}
</style>"""


def d(sec):
    return "" if STATIC else f' style="animation-delay:{sec:.2f}s"'


def sq(x, y, s, cls, delay, rx=1):
    return f'<rect class="s {cls}" x="{x:.1f}" y="{y:.1f}" width="{s:.1f}" height="{s:.1f}" rx="{rx}"{d(delay)}/>'


def txt(x, y, s, cls="", size=13, delay=0.0, anchor="start", fill=None, stroke=None):
    st = []
    if fill:
        st.append(f"fill:{fill}")
    if stroke:
        st.append(f"stroke:{stroke};stroke-width:4;paint-order:stroke;stroke-linejoin:round")
    if not STATIC:
        st.append(f"animation-delay:{delay:.2f}s")
    sa = f' style="{";".join(st)}"' if st else ""
    return (f'<text class="t {cls}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" '
            f'text-anchor="{anchor}"{sa}>{escape(str(s))}</text>')


def card(theme, h, body, w=W, title=""):
    t = THEMES[theme]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>{css(theme)}'
            f'<rect width="{w}" height="{h}" fill="{t["bg"]}"/>'
            f'{body}</svg>')


def section_title(label, cmd, x=24, y=34, delay=0.0):
    out = sq(x, y - 11, 11, "r", delay, rx=2)
    out += txt(x + 20, y, label, "b", 17, delay)
    if cmd:
        out += txt(x + 32 + len(label) * 10.6, y, cmd, "m", 13, delay + 0.1)
    return out


def wrap(text, width):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        if len(cur) + len(w_) + (1 if cur else 0) > width:
            lines.append(cur)
            cur = w_
        else:
            cur = (cur + " " + w_).strip()
    if cur:
        lines.append(cur)
    return lines


def fmt(n):
    return f"{n:,}".replace(",", ".")


# ---------------------------------------------------------------- dados
GQL = """query($login:String!){user(login:$login){
 repositories(ownerAffiliations:OWNER,isFork:false,first:100,orderBy:{field:STARGAZERS,direction:DESC}){
  totalCount nodes{stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
 pinnedItems(first:6,types:REPOSITORY){nodes{... on Repository{name description url isPrivate
  primaryLanguage{name} repositoryTopics(first:4){nodes{topic{name}}}}}}
 contributionsCollection{totalCommitContributions restrictedContributionsCount
  totalPullRequestContributions totalIssueContributions
  contributionCalendar{totalContributions weeks{contributionDays{contributionCount date contributionLevel}}}}}}"""

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def fetch(user, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": GQL, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "github-squares"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    u = data["data"]["user"]
    cc = u["contributionsCollection"]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    days = [(dd["date"], dd["contributionCount"], LEVELS.get(dd["contributionLevel"], 0))
            for wk in cc["contributionCalendar"]["weeks"] for dd in wk["contributionDays"]]
    pinned = [{
        "name": p["name"], "description": p.get("description") or "", "url": p["url"],
        "public": not p["isPrivate"],
        "tags": ([p["primaryLanguage"]["name"]] if p.get("primaryLanguage") else [])
                + [n["topic"]["name"] for n in p["repositoryTopics"]["nodes"]],
    } for p in u["pinnedItems"]["nodes"] if p]
    return {
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        "repos": u["repositories"]["totalCount"],
        "languages": langs,
        "total": cc["contributionCalendar"]["totalContributions"],
        "days": days,
        "pinned": pinned,
    }


def demo():
    rnd = random.Random(7)
    today = dt.date.today()
    start = today - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)  # começa no domingo
    days, n = [], (today - start).days + 1
    for i in range(n):
        day = start + dt.timedelta(days=i)
        ramp = 0.25 + 0.75 * (i / n)
        c = 0 if rnd.random() > 0.35 + 0.55 * ramp else int(rnd.random() * 14 * ramp) + 1
        days.append((day.isoformat(), c, 0))
    mx = max(c for _, c, _ in days) or 1
    days = [(a, c, 0 if c == 0 else min(4, 1 + int(3 * c / mx + 0.4))) for a, c, _ in days]
    return {"commits": 1870, "prs": 64, "issues": 23, "stars": 312, "repos": 24,
            "languages": {"JavaScript": 58, "CSS": 18, "HTML": 12, "Python": 8, "Shell": 4},
            "total": sum(c for _, c, _ in days), "days": days, "pinned": []}


# ---------------------------------------------------------------- cards
def portrait_cells(path, n, zoom=1.0):
    """Converte a foto em uma grade n x n de níveis 0..4 (0 = fundo apagado).
    Se a foto tiver fundo transparente (PNG), usa a transparência; senão, tenta
    apagar o fundo a partir da borda de cima."""
    from PIL import Image, ImageFilter
    src = Image.open(path)
    has_alpha = src.mode in ("RGBA", "LA") or "transparency" in src.info
    im = src.convert("RGBA")
    s = int(min(im.size) / max(zoom, 1.0))
    cx, cy = im.width // 2, im.height // 2
    im = im.crop((cx - s // 2, cy - s // 2, cx - s // 2 + s, cy - s // 2 + s))
    small = im.resize((n, n), Image.LANCZOS)
    if has_alpha:
        bg = {(x, y) for x in range(n) for y in range(n) if small.getpixel((x, y))[3] < 128}
    else:
        rgb = small.convert("RGB")
        top = [rgb.getpixel((x, 0)) for x in range(n)]
        ref = tuple(sorted(c[i] for c in top)[len(top) // 2] for i in range(3))
        bg, todo = set(), [(x, 0) for x in range(n)]
        while todo:
            x, y = todo.pop()
            if (x, y) in bg or not (0 <= x < n and 0 <= y < n) or math.dist(rgb.getpixel((x, y)), ref) > 26:
                continue
            bg.add((x, y))
            todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    gray = small.convert("RGB").convert("L").filter(ImageFilter.UnsharpMask(radius=1.2, percent=90, threshold=1))
    fg = sorted(gray.getpixel((x, y)) for y in range(n) for x in range(n) if (x, y) not in bg) or [0, 255]
    # níveis por quantis: cada tom de vermelho cobre uma fatia parecida da pessoa
    cuts = [fg[int(len(fg) * q)] for q in (0.30, 0.55, 0.78)]
    cells = {}
    for y in range(n):
        for x in range(n):
            if (x, y) in bg:
                continue
            v = gray.getpixel((x, y))
            cells[(x, y)] = 1 + sum(v > c for c in cuts)
    return cells


def monogram_cells(name, n):
    initials = (plain(name).strip()[:1] or "?").upper()
    pts, w = dot_text(initials)
    scale = max(1, min((n - 4) // w, (n - 4) // 7))
    ox, oy = (n - w * scale) // 2, (n - 7 * scale) // 2
    cells = {}
    for (c, r) in pts:
        for dx in range(scale):
            for dy in range(scale):
                cells[(ox + c * scale + dx, oy + r * scale + dy)] = 4 - ((r * scale + dy) * 2 // (7 * scale))
    rnd = random.Random(1)
    for x in range(n):
        for y in range(n):
            if (x, y) not in cells and rnd.random() < 0.04:
                cells[(x, y)] = 1
    return cells


def header(cfg, theme):
    n, size, x0, y0 = int(cfg.get("avatar_grid", 40)), 216, 22, 22
    avatar = os.path.join(ROOT, cfg.get("avatar", "avatar.png"))
    cells = portrait_cells(avatar, n, float(cfg.get("avatar_zoom", 1.0))) if os.path.exists(avatar) else monogram_cells(cfg["name"], n)
    step = size / n
    rnd = random.Random(3)
    body = ""
    for (x, y), lv in sorted(cells.items(), key=lambda k: (k[0][1], k[0][0])):
        lv = lv if theme == "dark" else 5 - lv  # no fundo claro, partes claras ficam claras
        body += sq(x0 + x * step, y0 + y * step, step - 1, f"l{lv}", y * 0.045 + rnd.random() * 0.35, rx=0.6)
    # display LCD 16x2 com o nome
    t = THEMES[theme]
    lines = cfg.get("lcd") or [cfg.get("display_name") or cfg["name"], ""]
    lines = [plain(l).upper()[:16] for l in (lines + ["", ""])[:2]]
    area_x, area_w = 278, W - 278 - 28
    bx, by, bw, bh = area_x, 40, area_w, 128          # moldura preta do LCD
    board = "#121417" if theme == "dark" else "#e3e7eb"
    bezel = "#000000" if theme == "dark" else "#24292f"
    body += f'<rect x="{area_x-10}" y="{y0-6}" width="{area_w+20}" height="{bh+by-y0+18}" rx="6" fill="{board}"/>'
    for hx, hy in ((area_x - 1, y0 + 3), (area_x + area_w + 1, y0 + 3),
                   (area_x - 1, by + bh + 3), (area_x + area_w + 1, by + bh + 3)):
        body += f'<circle cx="{hx}" cy="{hy}" r="4" fill="{t["bg"]}" stroke="{t["dim"]}" stroke-width="1.5"/>'
    for k in range(16):  # barra de pinos
        body += f'<rect x="{area_x+22+k*9}" y="{y0+1}" width="5" height="5" rx="1" fill="{t["dim"]}"/>'
    body += f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="5" fill="{bezel}"/>'
    sx, sy, sw, shh = bx + 12, by + 12, bw - 24, bh - 24
    body += f'<rect x="{sx}" y="{sy}" width="{sw}" height="{shh}" rx="3" class="l0"/>'
    pch, gap = 5.3, 4.0
    char_w = 5 * pch + gap
    ox = sx + (sw - (16 * char_w - gap)) / 2
    oy = sy + (shh - (16 * pch + 8)) / 2
    idx = 0
    for row, text in enumerate(lines):
        for col in range(16):
            ch = text[col] if col < len(text) else " "
            g = GLYPHS.get(ch, GLYPHS[" "])
            cx_, cy_ = ox + col * char_w, oy + row * (8 * pch + 8)
            lit_delay = 0.5 + idx * 0.07
            for r in range(8):
                for c in range(5):
                    x, y = cx_ + c * pch, cy_ + r * pch
                    on = r < 7 and g[r][c] == "#"
                    body += f'<rect class="u" x="{x:.1f}" y="{y:.1f}" width="{pch-1:.1f}" height="{pch-1:.1f}" rx=".6"/>'
                    if on:
                        body += sq(x, y, pch - 1, "r", lit_delay, rx=0.6)
            if ch != " " or col < len(text.rstrip()):
                idx += 1
    # cursor piscando depois do texto da 2ª linha (ou da 1ª, se a 2ª estiver vazia)
    crow = 1 if lines[1] else 0
    ccol = len(lines[crow])
    if ccol < 16:
        cx_, cy_ = ox + ccol * char_w, oy + crow * (8 * pch + 8)
        body += (f'<g class="t"{d(0.5 + idx * 0.07)}><rect class="cur r" x="{cx_:.1f}" y="{cy_ + 7*pch:.1f}" '
                 f'width="{5*pch-1:.1f}" height="{pch-1:.1f}"/></g>')
    ty = by + bh + 36
    for i, line in enumerate(wrap(cfg.get("tagline", ""), 46)[:2]):
        body += txt(area_x, ty + i * 20, line, "b", 15, 1.8 + i * 0.1)
    ly = ty + 20 * max(1, len(wrap(cfg.get("tagline", ""), 46)[:2])) + 4
    if cfg.get("location"):
        body += sq(area_x, ly - 9, 9, "r", 2.1, rx=1.5)
        body += txt(area_x + 16, ly, cfg["location"], "m", 13, 2.1)
    return card(theme, 260, body, title=f"{cfg['name']} — {cfg.get('tagline','')}")


def about(cfg, theme):
    log = cfg.get("about", [])
    h = 62 + len(log) * 34 + 10
    body = section_title("about", "git log --graph")
    x, y0 = 40, 74
    if len(log) > 1:
        body += f'<rect class="t r" x="{x+6}" y="{y0-4}" width="3" height="{(len(log)-1)*34+4}"{d(0.2)}/>'
    for i, msg in enumerate(log):
        y = y0 + i * 34
        dl = 0.3 + i * 0.25
        if i == 0:
            body += f'<rect class="s" x="{x}" y="{y-10}" width="15" height="15" rx="3" fill="none" stroke="{THEMES[theme]["red"]}" stroke-width="3"{d(dl)}/>'
        else:
            body += sq(x, y - 10, 15, "r", dl, rx=3)
        h7 = hashlib.sha1(msg.encode()).hexdigest()[:7]
        tx = x + 32
        body += txt(tx, y + 2, h7, "m", 14, dl + 0.05)
        tx += 8 * 8.6
        if i == 0:
            body += txt(tx, y + 2, "(HEAD → main)", "r b", 14, dl + 0.05)
            tx += 14 * 8.6
        body += txt(tx, y + 2, msg, "b", 14, dl + 0.1)
    return card(theme, h, body, title="about")


DEFAULT_COLORS = {
    "javascript": "#f7df1e", "typescript": "#3178c6", "react": "#61dafb", "next.js": "#e6e6e6",
    "node.js": "#5fa04e", "python": "#3776ab", "gsap": "#88ce02", "three.js": "#e6e6e6",
    "vite": "#9a6bff", "tailwind": "#38bdf8", "tailwindcss": "#38bdf8", "postgresql": "#4169e1",
    "figma": "#f24e1e", "git": "#f05032", "html": "#e34f26", "css": "#663399", "java": "#ea2d2e",
    "go": "#00add8", "rust": "#dea584", "docker": "#2496ed", "vue": "#42b883", "angular": "#dd0031",
    "flutter": "#02569b", "kotlin": "#7f52ff", "swift": "#f05138", "php": "#777bb4", "c#": "#9b4f96",
    "mongodb": "#47a248", "firebase": "#ffca28", "aws": "#ff9900", "linux": "#fcc624", "spring": "#6db33f", "extjs": "#86bc40", "tailwindcss": "#38bdf8",
}


DEFAULT_ABBR = {
    "javascript": "JS", "typescript": "TS", "react": "Re", "next.js": "Nx", "node.js": "No",
    "python": "Py", "gsap": "GS", "three.js": "3D", "vite": "Vi", "tailwind": "Tw", "tailwindcss": "Tw",
    "postgresql": "PG", "figma": "Fg", "git": "Git", "html": "H5", "css": "C3", "docker": "Dk",
    "java": "Jv", "go": "Go", "rust": "Rs", "vue": "Vu", "angular": "Ng", "flutter": "Fl", "kotlin": "Kt",
    "swift": "Sw", "php": "php", "c#": "C#", "mongodb": "Mg", "firebase": "Fb", "aws": "aws", "linux": "Lx", "spring": "Sp", "extjs": "Ex",
}


DEFAULT_CAT = {
    "angular": "frontend", "react": "frontend", "vue": "frontend", "next.js": "frontend", "typescript": "frontend",
    "javascript": "frontend", "html": "frontend", "css": "frontend", "tailwind": "frontend",
    "tailwindcss": "frontend", "gsap": "frontend", "three.js": "frontend", "vite": "frontend", "extjs": "frontend",
    "java": "backend", "spring": "backend", "python": "backend", "node.js": "backend", "go": "backend",
    "php": "backend", "c#": "backend", "rust": "backend", "postgresql": "backend", "mongodb": "backend",
    "flutter": "mobile", "kotlin": "mobile", "swift": "mobile", "firebase": "mobile",
    "docker": "infra", "aws": "infra", "linux": "infra", "git": "infra",
}


def stack_groups(cfg):
    st = cfg.get("stack", [])
    if isinstance(st, dict):
        return [(cat, [i if isinstance(i, dict) else {"name": i} for i in items]) for cat, items in st.items()]
    groups = {}
    for it in st:
        it = it if isinstance(it, dict) else {"name": it}
        cat = it.get("cat") or DEFAULT_CAT.get(it["name"].lower(), "outros")
        groups.setdefault(cat, []).append(it)
    return list(groups.items())


def stack(cfg, theme):
    t = THEMES[theme]
    groups = stack_groups(cfg)
    total = sum(len(v) for _, v in groups)
    col_x, tag_x0, max_x, row_h = 30, 196, W - 20, 36
    # pré-calcula as quebras de linha das etiquetas
    layout, y = [], 72
    for cat, items in groups:
        x, rows_used, placed = tag_x0, 1, []
        for it in items:
            tw_ = 20 + len(it["name"]) * 7.9 + 22
            if x + tw_ - 22 > max_x and x > tag_x0:
                x, rows_used = tag_x0, rows_used + 1
            placed.append((it, x, y + (rows_used - 1) * row_h))
            x += tw_
        layout.append((cat, y, placed))
        y += rows_used * row_h
    h = y - row_h + 30
    body = section_title("stack", f"tree ~/stack   {len(groups)} pastas, {total} itens")
    for gi, (cat, gy, placed) in enumerate(layout):
        last = gi == len(layout) - 1
        dl = 0.2 + gi * 0.35
        lc = t["muted"]
        if gi == 0:
            body += (f'<rect class="t" x="{col_x}" y="{gy-22}" width="2" height="{layout[-1][1]-gy+17}" '
                     f'fill="{lc}" opacity=".6"{d(0.15)}/>')
        body += f'<rect class="t" x="{col_x}" y="{gy-5}" width="22" height="2" fill="{lc}" opacity=".6"{d(dl)}/>'
        body += txt(col_x + 32, gy, f"{cat}/", "r b", 14, dl + 0.05)
        body += txt(col_x + 32 + (len(cat) + 2) * 8.6, gy, str(len(placed)), "m", 12, dl + 0.1)
        for k, (it, x, ty_) in enumerate(placed):
            color = it.get("color") or DEFAULT_COLORS.get(it["name"].lower(), t["red"])
            dk = dl + 0.15 + k * 0.08
            for a_ in range(2):
                for b_ in range(2):
                    body += f'<rect class="s" x="{x + a_*6:.1f}" y="{ty_ - 11 + b_*6:.1f}" width="5" height="5" fill="{color}"{d(dk + (a_+b_)*0.04)}/>'
            body += txt(x + 18, ty_, it["name"], "b", 13, dk + 0.1)
    return card(theme, h, body, title="stack")


def stats(data, theme):
    h = 300
    body = section_title("stats", "")
    vals = [("commits", data["commits"]), ("PRs", data["prs"]), ("issues", data["issues"]),
            ("stars", data["stars"]), ("repos", data["repos"])]
    mx = max(v for _, v in vals) or 1
    rows, slat, bw = 22, 8.0, 56
    base = 250
    for i, (label, v) in enumerate(vals):
        x = 34 + i * 86
        n = max(2, round(rows * math.log10(v + 1) / math.log10(mx + 1)))
        dl0 = 0.2 + i * 0.25
        for k in range(n):
            lv = 4 if k >= n - 2 else 3 if k > n * 0.45 else 2
            body += f'<rect class="s l{lv}" x="{x}" y="{base - (k+1)*slat:.1f}" width="{bw}" height="{slat-1.5:.1f}" rx="1"{d(dl0 + k*0.04)}/>'
        body += txt(x + bw / 2, base - n * slat - 10, fmt(v), "b", 17, dl0 + n * 0.04, "middle")
        body += txt(x + bw / 2, base + 22, label, "m", 13, dl0, "middle")
    # linguagens em waffle 10x10
    langs = sorted(data["languages"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs) or 1
    top = langs[:4]
    rest = total - sum(v for _, v in top)
    if rest > 0:
        top.append(("Outras", rest))
    pct = [(n_, v / total * 100) for n_, v in top]
    counts = [round(p) for _, p in pct]
    counts[0] += 100 - sum(counts)
    lx, ly, c = 466, 62, 17.0
    body += sq(lx, ly - 11, 11, "r", 0.1, rx=2) + txt(lx + 20, ly, "languages", "b", 17, 0.1)
    idx, k = [], 0
    for li, cnt in enumerate(counts):
        idx += [li] * cnt
    for col in range(10):
        for row in range(10):
            li = idx[col * 10 + row] if col * 10 + row < len(idx) else len(counts) - 1
            body += sq(lx + col * c, ly + 22 + row * c, c - 2.5, f"a{li}", 0.6 + col * 0.06 + row * 0.03, rx=1.5)
            k += 1
    for li, (name, p) in enumerate(pct):
        yy = ly + 34 + li * 26
        body += sq(lx + 186, yy - 10, 11, f"a{li}", 1.4 + li * 0.1, rx=2)
        body += txt(lx + 204, yy, name, "b", 13, 1.4 + li * 0.1)
        body += txt(W - 26, yy, f"{p:.1f}%", "m", 12, 1.5 + li * 0.1, "end")
    return card(theme, h, body, title="stats")


def streak(data, theme):
    days = data["days"][-371:]
    first = dt.date.fromisoformat(days[0][0])
    offset = (first.weekday() + 1) % 7  # domingo = 0
    cell, x0, y0 = 14.0, 62, 80
    h = y0 + 7 * cell + 64
    body = section_title("streak", "")
    body += txt(x0 - 12, y0 + 1 * cell + 10, "Seg", "m", 11, 0.1, "end")
    body += txt(x0 - 12, y0 + 3 * cell + 10, "Qua", "m", 11, 0.1, "end")
    body += txt(x0 - 12, y0 + 5 * cell + 10, "Sex", "m", 11, 0.1, "end")
    last_month = None
    for i, (date, cnt, lv) in enumerate(days):
        pos = i + offset
        wk, wd = divmod(pos, 7)
        x, y = x0 + wk * cell, y0 + wd * cell
        dd = dt.date.fromisoformat(date)
        if wd == 0 or i == 0:
            if dd.month != last_month and dd.day <= 7:
                body += txt(x, y0 - 12, MONTHS[dd.month - 1], "m", 11, 0.15 + wk * 0.03)
            last_month = dd.month if dd.day <= 7 else last_month
        body += sq(x, y, cell - 3, f"l{lv}", 0.2 + wk * 0.04 + wd * 0.02, rx=2)
    # sequências
    cur = longest = run = 0
    for _, c_, _ in days:
        run = run + 1 if c_ > 0 else 0
        longest = max(longest, run)
    for _, c_, _ in reversed(days):
        if c_ > 0:
            cur += 1
        elif cur == 0:
            continue  # hoje ainda sem commit não zera
        else:
            break
    by = y0 + 7 * cell + 34
    body += txt(x0, by, f"{fmt(data['total'])} contribuições no último ano", "b", 14, 2.4)
    body += txt(W - 26, by, f"sequência atual {cur} dias  ·  maior {longest} dias", "m", 13, 2.5, "end")
    # legenda
    lx = W - 26 - 5 * 14 - 34
    body += txt(lx - 8, 36, "menos", "m", 11, 0.1, "end")
    for i in range(5):
        body += sq(lx + i * 14, 26, 11, f"l{i}", 0.1 + i * 0.05, rx=2)
    body += txt(lx + 5 * 14 + 4, 36, "mais", "m", 11, 0.1)
    return card(theme, h, body, title="streak")


def project(p, theme, i):
    w, h = 412, 160
    t = THEMES[theme]
    body = ""
    body += f'<rect class="t" x="22" y="24" width="12" height="15" rx="2" fill="none" stroke="{t["muted"]}" stroke-width="1.6"{d(0.1)}/>'
    body += txt(44, 37, p["name"], "r b", 17, 0.15)
    pub_x = 52 + len(p["name"]) * 10.3
    body += txt(pub_x, 36, "Public" if p.get("public", True) else "Private", "m", 11.5, 0.25)
    for k, cls in enumerate(["l4", "l3", "l2"]):
        body += sq(w - 64 + k * 14, 26, 10, cls, 0.3 + k * 0.1, rx=1.5)
    for j, line in enumerate(wrap(p.get("description", ""), 46)[:3]):
        body += txt(22, 68 + j * 19, line, "", 13, 0.4 + j * 0.1)
    tx = 22
    for k, tag in enumerate(p.get("tags", [])[:4]):
        if k == 0:
            body += sq(tx, 126, 11, "r", 0.8, rx=5.5)
            tx += 18
        body += txt(tx, 136, tag, "b" if k == 0 else "m", 12.5, 0.8 + k * 0.1)
        tx += len(tag) * 7.6 + 18
    return card(theme, h, body, w=w, title=p["name"])


def projects_title(theme):
    return card(theme, 52, section_title("projects", "gh repo list --pinned", y=33), title="projects")


CONTACT_COLORS = {"instagram": "#e1306c", "github": "#8b949e", "linkedin": "#0a66c2", "x": "#e6e6e6",
                  "twitter": "#1d9bf0", "youtube": "#ff3b30", "tiktok": "#25f4ee", "behance": "#1769ff",
                  "dribbble": "#ea4c89", "whatsapp": "#25d366", "discord": "#5865f2"}

ICONS = {  # pictogramas genéricos 9x7
    "instagram": ["...###...", "#########", "#..###..#", "#.#...#.#", "#.#...#.#", "#..###..#", "#########"],
    "email":     ["#########", "##.....##", "#.#...#.#", "#..#.#..#", "#...#...#", "#.......#", "#########"],
    "linkedin":  ["...###...", "...#.#...", "#########", "#.......#", "####.####", "#.......#", "#########"],
    "discord":   [".#######.", "#.......#", "#.#.#.#.#", "#.......#", ".#######.", "...##....", "...#....."],
    "github":    ["#########", "#.......#", "#.#.....#", "#..#....#", "#.#..##.#", "#.......#", "#########"],
    "whatsapp":  [".#######.", "#.......#", "#..##...#", "#...##..#", "#.......#", ".#######.", "#........"],
    "youtube":   [".#######.", "#..#....#", "#..##...#", "#..###..#", "#..##...#", "#..#....#", ".#######."],
    "site":      ["..#####..", ".#..#..#.", "#########", "#...#...#", "#########", ".#..#..#.", "..#####.."],
}
ICON_ALIASES = {"e-mail": "email", "mail": "email", "portfolio": "site", "portfólio": "site", "web": "site"}


def handle_of(c):
    if c.get("handle"):
        return c["handle"]
    url = c.get("url", "")
    if url.startswith("mailto:"):
        return url[7:]
    seg = [x for x in url.split("?")[0].rstrip("/").split("/") if x]
    h_ = seg[-1] if len(seg) > 2 else (seg[-1].replace("www.", "") if seg else "")
    if "instagram" in url or "twitter" in url or "x.com" in url or "tiktok" in url:
        h_ = "@" + h_.lstrip("@")
    return h_


def contacts_title(theme):
    return card(theme, 52, section_title("connect", "ping --all", y=33), title="connect")


def contact(c, theme, i):
    w, h = 162, 66
    t = THEMES[theme]
    key = ICON_ALIASES.get(c["label"].lower(), c["label"].lower())
    color = c.get("color") or CONTACT_COLORS.get(key, t["red"])
    icon = ICONS.get(key, ["#########"] + ["#.......#"] * 5 + ["#########"])
    body = ""
    ps = 3.6
    ix, iy = 33 - 9 * ps / 2, 33 - 7 * ps / 2
    for r, row in enumerate(icon):
        for k, v in enumerate(row):
            if v == "#":
                body += f'<rect class="s" x="{ix+k*ps:.1f}" y="{iy+r*ps:.1f}" width="{ps-0.6:.1f}" height="{ps-0.6:.1f}" fill="{color}"{d(i*0.15 + (r+k)*0.025)}/>'
    body += txt(64, 30, c["label"], "b", 14, i * 0.15 + 0.3)
    hd = handle_of(c)
    if len(hd) > 15:
        hd = hd[:14] + "…"
    body += txt(64, 48, hd, "m", 10.5 if len(hd) > 13 else 11, i * 0.15 + 0.4)
    body += f'<rect class="t" x="{w-16}" y="12" width="5" height="5" rx="1" fill="{color}"{d(i*0.15+0.5)}/>'
    return card(theme, h, body, w=w, title=c["label"])


def picture(name, alt, width=None, link=None):
    wa = f' width="{width}"' if width else ' width="100%"'
    img = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
           f'<source media="(prefers-color-scheme: light)" srcset="assets/{name}-light.svg">'
           f'<img alt="{escape(alt)}" src="assets/{name}-dark.svg"{wa}></picture>')
    return f'<a href="{escape(link)}">{img}</a>' if link else img


def main():
    cfg = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
    set_palette(cfg.get("cor", "vermelho"))
    user = cfg.get("github_user", "").strip()
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    data = None
    if user and token:
        try:
            data = fetch(user, token)
            print(f"Dados reais carregados de @{user}.")
        except Exception as e:
            print("Aviso: não consegui buscar no GitHub, usando dados de demonstração.", e)
    if data is None:
        data = demo()
        print("Usando dados de demonstração (sem github_user ou sem token).")

    avatar = os.path.join(ROOT, cfg.get("avatar", "avatar.png"))
    if user and not os.path.exists(avatar):
        try:
            urllib.request.urlretrieve(f"https://github.com/{user}.png?size=400", avatar)
            print("Foto baixada do GitHub.")
        except Exception as e:
            print("Aviso: não consegui baixar a foto do GitHub.", e)

    projects = cfg.get("projects") or data["pinned"]
    os.makedirs(ASSETS, exist_ok=True)
    for f in os.listdir(ASSETS):
        if f.endswith(".svg"):
            os.remove(os.path.join(ASSETS, f))

    def save(name, fn):
        for th in THEMES:
            with open(os.path.join(ASSETS, f"{name}-{th}.svg"), "w", encoding="utf-8") as fh:
                fh.write(fn(th))

    save("header", lambda th: header(cfg, th))
    save("about", lambda th: about(cfg, th))
    save("stack", lambda th: stack(cfg, th))
    save("stats", lambda th: stats(data, th))
    save("streak", lambda th: streak(data, th))
    save("projects", projects_title)
    for i, p in enumerate(projects[:6]):
        save(f"project-{i+1}", lambda th, p=p, i=i: project(p, th, i))
    if cfg.get("contacts"):
        save("connect", contacts_title)
    for i, c in enumerate(cfg.get("contacts", [])):
        save(f"contact-{i+1}", lambda th, c=c, i=i: contact(c, th, i))

    md = ["<!-- Gerado por scripts/build.py — edite config.json, não este arquivo. -->", '<div align="center">', ""]
    md += [picture("header", cfg["name"]), "", picture("about", "about"), "", picture("stack", "stack"), "",
           picture("stats", "stats"), "", picture("streak", "streak"), ""]
    if projects:
        md += [picture("projects", "projects"), ""]
        for i in range(0, min(len(projects), 6), 2):
            pair = projects[i:i + 2]
            md.append("".join(picture(f"project-{i+k+1}", p["name"], "49%",
                                      (p["url"] or None) if "url" in p else (f"https://github.com/{user}/{p['name']}" if user else None))
                              + (" " if k == 0 else "") for k, p in enumerate(pair)))
            md.append("")
    if cfg.get("contacts"):
        md += [picture("connect", "connect"), ""]
        md.append(" ".join(picture(f"contact-{i+1}", c["label"], "162", c.get("url"))
                           for i, c in enumerate(cfg["contacts"])))
        md.append("")
    md += ["</div>", ""]
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    print("Pronto: README.md e assets/ atualizados.")


if __name__ == "__main__":
    main()

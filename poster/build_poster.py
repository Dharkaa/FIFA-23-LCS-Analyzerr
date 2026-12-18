"""Membangun poster tugas besar (A3) dari poster/data.json.

    python3 poster/build_poster.py          # tulis poster/poster.html
    node poster/render.js                   # ekspor poster.pdf dan poster.png

Semua angka di poster dibaca dari data.json (hasil `go run ./cmd/posterdata`).
"""
import html
import json
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
D = json.loads((HERE / "data.json").read_text())

# ---------------------------------------------------------------- warna
IT = "#5B4BC4"     # iteratif
REC = "#D1567F"    # rekursif
LCS = "#8457E0"
OVR = "#4A55A2"
POT = "#B0436E"
INK = "#15172B"
MUTED = "#6B6F86"
GRID = "#E3E5EF"


def idn(x, d=2):
    """Format angka gaya Indonesia: 1.234,56."""
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def esc(s):
    return html.escape(s, quote=True)


def clean_name(n):
    # Sebagian nama di CSV diawali kode musim seperti "22\u00a0".
    n = n.replace("\u00a0", " ")
    parts = n.split(" ", 1)
    if len(parts) == 2 and parts[0].isdigit():
        n = parts[1]
    return n


# ---------------------------------------------------------------- grafik garis
def line_chart(series, w, h, ymax, ystep, unit="ms", fill=None, end_labels=True):
    """series: list of (label, color, [(x, y)], dashed)."""
    pl, pr, pt, pb = 8, 52, 22, 22
    iw, ih = w - pl - pr, h - pt - pb
    xs = [p[0] for p in series[0][2]]
    xmin, xmax = 0, max(xs)

    def X(v):
        return pl + (v - xmin) / (xmax - xmin) * iw

    def Y(v):
        return pt + ih - v / ymax * ih

    out = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" class="chart">']
    # grid + label y (kanan)
    v = 0
    while v <= ymax + 1e-9:
        y = Y(v)
        out.append(f'<line x1="{pl}" x2="{pl+iw}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        lab = f"{idn(v,0)} {unit}" if v in (0, ymax) else idn(v, 0)
        out.append(f'<text x="{pl+iw+8}" y="{y+3.5:.1f}" class="ax">{lab}</text>')
        v += ystep
    for xv in xs:
        out.append(f'<text x="{X(xv):.1f}" y="{h-6}" class="ax" text-anchor="middle">{xv//1000}k</text>')
    out.append(f'<text x="{pl}" y="{h-6}" class="ax">N</text>')
    for label, color, pts, dashed in series:
        pts = [(0, 0)] + pts
        path = " ".join(f"{'M' if i == 0 else 'L'}{X(a):.1f},{Y(b):.1f}" for i, (a, b) in enumerate(pts))
        if fill and label == fill:
            area = path + f" L{X(pts[-1][0]):.1f},{Y(0):.1f} L{X(0):.1f},{Y(0):.1f} Z"
            out.append(f'<path d="{area}" fill="{color}" opacity="0.10"/>')
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        out.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="2.4" stroke-linejoin="round"{dash}/>')
        for a, b in pts[1:]:
            out.append(f'<circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="2.8" fill="#fff" stroke="{color}" stroke-width="1.8"/>')
        if end_labels:
            a, b = pts[-1]
            lowest = b == min(s[2][-1][1] for s in series)
            ly = Y(b) + 19 if lowest else Y(b) - 9
            out.append(
                f'<text x="{X(a)-8:.1f}" y="{ly:.1f}" text-anchor="end" class="endlab" fill="{color}">'
                f'{esc(label)} · {idn(b)} ms</text>')
    out.append("</svg>")
    return "\n".join(out)


def series(key, field):
    return [(p["N"], p[field]) for p in D[key]]


# ---------------------------------------------------------------- donut
def donut(pct, size=136, stroke=14):
    r = (size - stroke) / 2
    c = 2 * math.pi * r
    on = c * pct / 100
    cx = cy = size / 2
    return f'''<svg viewBox="0 0 {size} {size}" width="{size}" height="{size}">
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="rgba(255,255,255,.12)" stroke-width="{stroke}"/>
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#C9B6FF" stroke-width="{stroke}"
          stroke-dasharray="{on:.1f} {c:.1f}" stroke-linecap="round" transform="rotate(-90 {cx} {cy})"/>
</svg>'''


# ---------------------------------------------------------------- contoh 8 pemain
small = D["small"]
ov, po = small["overall"], small["potential"]
lcs_ids = small["lcs"]["lcs_ids"]
lcs_set = set(lcs_ids)


def bump_chart(w=300, h=200):
    top, row = 28, 23.5
    lx, rx = 118, w - 118
    pos_p = {p["ID"]: i for i, p in enumerate(po)}
    out = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" class="bump">']
    out.append(f'<text x="0" y="12" class="bh" fill="{OVR}">RANKING OVERALL (X)</text>')
    out.append(f'<text x="{w}" y="12" text-anchor="end" class="bh" fill="{POT}">RANKING POTENTIAL (Y)</text>')
    # garis: non-LCS dulu, lalu LCS di atas
    for want in (False, True):
        for i, p in enumerate(ov):
            if (p["ID"] in lcs_set) != want:
                continue
            j = pos_p[p["ID"]]
            y1, y2 = top + i * row, top + j * row
            col, sw, op = (LCS, 3, 1) if want else ("#B9BCCD", 1.4, 1)
            out.append(
                f'<path d="M{lx+6},{y1} C{(lx+rx)/2},{y1} {(lx+rx)/2},{y2} {rx-6},{y2}" fill="none" '
                f'stroke="{col}" stroke-width="{sw}" opacity="{op}"/>')
    for i, p in enumerate(ov):
        y = top + i * row
        b = p["ID"] in lcs_set
        out.append(f'<text x="{lx-4}" y="{y+4}" text-anchor="end" class="bn{" on" if b else ""}">'
                   f'{esc(clean_name(p["Name"]))} <tspan class="bv">{p["O"]}</tspan></text>')
        out.append(f'<circle cx="{lx+6}" cy="{y}" r="4" fill="{LCS if b else "#C8CBD9"}"/>')
    for j, p in enumerate(po):
        y = top + j * row
        b = p["ID"] in lcs_set
        out.append(f'<circle cx="{rx-6}" cy="{y}" r="4" fill="{LCS if b else "#C8CBD9"}"/>')
        out.append(f'<text x="{rx+4}" y="{y+4}" class="bn{" on" if b else ""}">'
                   f'<tspan class="bv">{p["P"]}</tspan> {esc(clean_name(p["Name"]))}</text>')
    out.append("</svg>")
    return "\n".join(out)


def initials(name):
    name = clean_name(name)
    parts = [x for x in name.replace(".", " ").split() if x]
    return (parts[0][0] + parts[-1][0]).upper() if len(parts) > 1 else parts[0][:2].upper()


def dp_table():
    x = [p["ID"] for p in ov]
    y = [p["ID"] for p in po]
    n, m = len(x), len(y)
    T = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if x[i - 1] == y[j - 1]:
                T[i][j] = T[i - 1][j - 1] + 1
            elif T[i - 1][j] >= T[i][j - 1]:
                T[i][j] = T[i - 1][j]
            else:
                T[i][j] = T[i][j - 1]
    # jalur backtracking (aturan yang sama dengan lcs.ReconstructPath)
    path, match = {(n, m)}, set()
    i, j = n, m
    while i > 0 and j > 0:
        if x[i - 1] == y[j - 1]:
            match.add((i, j))
            i, j = i - 1, j - 1
        elif T[i - 1][j] >= T[i][j - 1]:
            i -= 1
        else:
            j -= 1
        path.add((i, j))
    assert T[n][m] == small["lcs"]["length"]
    rows = ['<table class="dp"><tr><th></th><th>∅</th>' +
            "".join(f'<th class="py">{initials(p["Name"])}</th>' for p in po) + "</tr>"]
    for i in range(n + 1):
        head = "∅" if i == 0 else initials(ov[i - 1]["Name"])
        cells = []
        for j in range(m + 1):
            cls = "m" if (i, j) in match else ("p" if (i, j) in path else "")
            if i == 0 or j == 0:
                cls += " b"
            cells.append(f'<td class="{cls.strip()}">{T[i][j]}</td>')
        rows.append(f'<tr><th class="{"px" if i else ""}">{head}</th>{"".join(cells)}</tr>')
    rows.append("</table>")
    return "\n".join(rows)


# ---------------------------------------------------------------- baseline acak
def baseline_bars(w=306):
    b = D["n500"]["base"]
    lcs = D["n500"]["lcs"]
    tie = D["n500_tie"]
    rows = [
        ("Overall vs Potential", lcs, LCS, f"{lcs} · {idn(lcs/5,1)}%"),
        ("Tie-breaker ID menurun", tie, "#A58BEA", f"{tie} · {idn(tie/5,1)}%"),
        ("Rata-rata urutan acak (30×)", b["mean_length"], "#9A9DB2", f"{idn(b['mean_length'],2)} · {idn(b['mean_similarity_percent'],1)}%"),
        ("2√N (perkiraan teori)", b["theoretical_2sqrt_n"], "#C9CBD8", f"≈ {idn(b['theoretical_2sqrt_n'],1)}"),
    ]
    mx = 130
    lw, bw = 150, w - 150 - 70
    out = [f'<svg viewBox="0 0 {w} {len(rows)*28+4}" width="{w}" height="{len(rows)*28+4}">']
    for k, (lab, v, col, txt) in enumerate(rows):
        y = 4 + k * 28
        out.append(f'<text x="0" y="{y+13}" class="bl">{esc(lab)}</text>')
        out.append(f'<rect x="{lw}" y="{y+2}" width="{bw}" height="16" rx="8" fill="#F1F2F7"/>')
        out.append(f'<rect x="{lw}" y="{y+2}" width="{bw*v/mx:.1f}" height="16" rx="8" fill="{col}"/>')
        out.append(f'<text x="{lw + bw*v/mx + 6:.1f}" y="{y+14}" class="bv2">{txt}</text>')
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------- angka utama
s = D["summary"]
r = D["ranges"]
allp = D["all"]
sim_all = 100 * allp["lcs"] / allp["n"]
ds10, best10, worst10 = D["dataset"][-1], D["best"][-1], D["worst"][-1]
ratio_lo = min(p["RecMs"] / p["ItMs"] for p in D["dataset"])
ratio_hi = max(p["RecMs"] / p["ItMs"] for p in D["dataset"])
sims = [p["Sim"] for p in D["dataset"]]
base = D["n500"]["base"]
x_base = D["n500"]["lcs"] / base["mean_length"]
env = D["env"]

chart_ds = line_chart(
    [("Rekursif", REC, series("dataset", "RecMs"), False),
     ("Iteratif", IT, series("dataset", "ItMs"), True)],
    w=666, h=150, ymax=600, ystep=150, fill="Rekursif")
chart_best = line_chart(
    [("Iteratif", IT, series("best", "ItMs"), True),
     ("Rekursif", REC, series("best", "RecMs"), False)],
    w=486, h=112, ymax=200, ystep=50, fill="Iteratif")
chart_worst = line_chart(
    [("Rekursif", REC, series("worst", "RecMs"), False),
     ("Iteratif", IT, series("worst", "ItMs"), True)],
    w=486, h=112, ymax=600, ystep=150, fill="Rekursif")

V = {
    "PLAYERS": idn(s["players"], 0),
    "COLS": str(s["cols"]),
    "REJ": str(s["rejected"]),
    "OMIN": str(r[0]), "OMAX": str(r[1]), "PMIN": str(r[2]), "PMAX": str(r[3]),
    "GAP": idn(r[4], 0), "GAPPCT": idn(100 * r[4] / s["players"], 0),
    "ALL_LCS": idn(allp["lcs"], 0), "ALL_N": idn(allp["n"], 0), "ALL_SIM": idn(sim_all, 2),
    "DONUT": donut(sim_all),
    "XBASE": idn(x_base, 1),
    "RLO": idn(ratio_lo, 1), "RHI": idn(ratio_hi, 1),
    "SIMLO": idn(min(sims), 1), "SIMHI": idn(max(sims), 1),
    "DS_IT": idn(ds10["ItMs"]), "DS_REC": idn(ds10["RecMs"]), "DS_L": idn(ds10["L"], 0),
    "DS_RATIO": idn(ds10["RecMs"] / ds10["ItMs"], 1), "DS_MB": idn(ds10["ItMB"], 0),
    "B_IT": idn(best10["ItMs"]), "B_REC": idn(best10["RecMs"]),
    "B_CELLS": idn(best10["Cells"] * 100, 2),
    "W_IT": idn(worst10["ItMs"]), "W_REC": idn(worst10["RecMs"]),
    "W_CELLS": idn(worst10["Cells"] * 100, 2),
    "W_RATIO": idn(worst10["RecMs"] / worst10["ItMs"], 1),
    "B_RATIO": idn(best10["ItMs"] / best10["RecMs"], 2),
    "CHART_DS": chart_ds, "CHART_BEST": chart_best, "CHART_WORST": chart_worst,
    "BUMP": bump_chart(), "DPTABLE": dp_table(), "BASEBARS": baseline_bars(),
    "SMALL_L": str(small["lcs"]["length"]), "SMALL_N": str(len(ov)),
    "SMALL_SIM": idn(100 * small["lcs"]["length"] / len(ov), 0),
    "TIED": str(D["tied"]),
    "BMIN": str(base["min_length"]), "BMAX": str(base["max_length"]),
    "ENV": esc(f'Go {env["go_version"].removeprefix("go")} · {env["os"]}/{env["arch"]} · '
               f'{env["cpu_model"]} · {env["num_cpu"]} core · median 7 pengulangan'),
}

tpl = (HERE / "poster.template.html").read_text()
for k, v in V.items():
    tpl = tpl.replace("{{" + k + "}}", v)
assert "{{" not in tpl, tpl[tpl.index("{{"):tpl.index("{{") + 40]
(HERE / "poster.html").write_text(tpl)
print("poster.html ditulis")

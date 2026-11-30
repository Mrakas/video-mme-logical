"""Render the Video-MME-Logical leaderboard bar chart from leaderboard.json.

Usage: python leaderboard/make_chart.py
Writes docs/figures/leaderboard-light.svg, docs/figures/leaderboard-dark.svg
(for the README) and leaderboard/leaderboard-inline.svg (a theme-aware copy
that is pasted into docs/index.html between the LEADERBOARD-CHART markers).
"""
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "leaderboard" / "leaderboard.json").read_text())

ORG_COLORS = {  # light, dark
    "Google": ("#34A853", "#4CC06C"),
    "OpenAI": ("#202123", "#E4E4E7"),
    "ByteDance Seed": ("#00B8C8", "#22D3E0"),
    "Qwen": ("#FF6A00", "#FF8A33"),
    "WeMM": ("#1F6FEB", "#58A6FF"),
    "OpenMOSS": ("#D6336C", "#F06595"),
    "OpenBMB": ("#7950F2", "#9775FA"),
    "InternVL": ("#1098AD", "#3BC9DB"),
    "Moonshot": ("#495057", "#ADB5BD"),
    "LLaVA": ("#C2255C", "#E64980"),
}

THEMES = {
    "light": {"bg": "#FFFFFF", "fg": "#18181B", "muted": "#52525B", "grid": "#E4E4E7", "axis": "#3F3F46"},
    "dark": {"bg": "#0D1117", "fg": "#F4F4F5", "muted": "#A1A1AA", "grid": "#30363D", "axis": "#A1A1AA"},
}

BAR_W, GAP, LEFT, RIGHT = 30, 12, 120, 24
TOP, PLOT_H, LABEL_H = 132, 300, 210


def render(theme=None):
    """theme in THEMES -> fixed colors; None -> CSS classes driven by data-theme."""
    models = sorted(DATA["models"], key=lambda m: (-m["score"], m["name"]))
    n = len(models)
    width = LEFT + n * (BAR_W + GAP) - GAP + RIGHT
    height = TOP + PLOT_H + LABEL_H
    ymax = 35.0
    y = lambda v: TOP + PLOT_H - v / ymax * PLOT_H
    orgs = list(dict.fromkeys(m["org"] for m in models))

    if theme:
        t = THEMES[theme]
        fill = lambda org: ORG_COLORS[org][0 if theme == "light" else 1]
        cls = lambda c: ""
        col = lambda k: f' fill="{t[k]}"'
        stroke = lambda k: f' stroke="{t[k]}"'
    else:
        fill = None
        cls = lambda c: f' class="{c}"'
        col = lambda k: ""
        stroke = lambda k: ""

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="vml-lb-title vml-lb-desc" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif">']
    out.append('<title id="vml-lb-title">Video-MME-Logical leaderboard</title>')
    desc = "; ".join(f'{m["name"]} {m["score"]:.1f}' for m in models)
    out.append(f'<desc id="vml-lb-desc">Overall accuracy (%). {escape(desc)}</desc>')
    if not theme:
        rules = []
        for i, org in enumerate(orgs):
            rules.append(f".vlb-o{i}{{fill:{ORG_COLORS[org][0]}}}")
        dark = []
        for i, org in enumerate(orgs):
            dark.append(f".vlb-o{i}{{fill:{ORG_COLORS[org][1]}}}")
        light_base = ".vlb-fg{fill:#18181B}.vlb-mu{fill:#52525B}.vlb-grid{stroke:#E4E4E7}.vlb-axis{stroke:#3F3F46}.vlb-in{fill:#FFFFFF}"
        dark_base = ".vlb-in{fill:#111318}.vlb-fg{fill:#F4F4F5}.vlb-mu{fill:#A1A1AA}.vlb-grid{stroke:#3F3F46}.vlb-axis{stroke:#A1A1AA}"
        scope = lambda css, sel: re.sub(r"(\.vlb-[\w-]+)", sel + r" \1", css)
        out.append("<style>" + light_base + "".join(rules)
                   + scope(dark_base + "".join(dark), '[data-theme="dark"]')
                   + "@media (prefers-color-scheme: dark){" + scope(dark_base + "".join(dark), '[data-theme="device"]') + "}"
                   + "</style>")
    else:
        out.append(f'<rect width="{width}" height="{height}" rx="12" fill="{THEMES[theme]["bg"]}"/>')

    # Title + subtitle
    out.append(f'<text x="24" y="40" font-size="26" font-weight="700"{col("fg")}{cls("vlb-fg")}>Video-MME-Logical Leaderboard</text>')
    out.append(f'<text x="24" y="66" font-size="15"{col("muted")}{cls("vlb-mu")}>Overall accuracy (%) · human level {DATA["human_level"]} · † reported by other teams, not reproduced by us</text>')

    # Legend
    lx, ly = 24, 96
    for i, org in enumerate(orgs):
        c = f' fill="{fill(org)}"' if theme else ""
        out.append(f'<rect x="{lx}" y="{ly - 11}" width="12" height="12" rx="3"{c}{cls(f"vlb-o{i}")}/>')
        out.append(f'<text x="{lx + 17}" y="{ly}" font-size="13"{col("muted")}{cls("vlb-mu")}>{escape(org)}</text>')
        lx += 17 + 7.4 * len(org) + 20

    # Grid
    for v in range(0, 36, 5):
        yy = y(v)
        if v:
            out.append(f'<line x1="{LEFT}" x2="{width - RIGHT}" y1="{yy:.1f}" y2="{yy:.1f}" stroke-dasharray="4 4"{stroke("grid")}{cls("vlb-grid")}/>')
        out.append(f'<text x="{LEFT - 8}" y="{yy + 4:.1f}" font-size="12" text-anchor="end"{col("muted")}{cls("vlb-mu")}>{v}</text>')

    for i, m in enumerate(models):
        x = LEFT + i * (BAR_W + GAP)
        org_i = orgs.index(m["org"])
        top = min(y(m["score"]), TOP + PLOT_H - 3)
        h = TOP + PLOT_H - top
        ext = m["source"] != "paper"
        c = f' fill="{fill(m["org"])}"' if theme else ""
        out.append(f'<rect x="{x}" y="{top:.1f}" width="{BAR_W}" height="{h:.1f}" rx="5"{c}{cls(f"vlb-o{org_i}")}><title>{escape(m["name"])}: {m["score"]:.1f}</title></rect>')
        label = f'{m["score"]:.1f}'
        if h >= 46:
            ly2 = top + h / 2 + 4
            if theme:
                lc = ' fill="#111318"' if theme == "dark" else ' fill="#FFFFFF"'
            else:
                lc = ' class="vlb-in"'
            out.append(f'<text x="{x + BAR_W / 2}" y="{ly2:.1f}" font-size="12" font-weight="600" text-anchor="middle"{lc}>{label}</text>')
        else:
            out.append(f'<text x="{x + BAR_W / 2}" y="{top - 6:.1f}" font-size="12" font-weight="600" text-anchor="middle"{col("fg")}{cls("vlb-fg")}>{label}</text>')
        name = escape(m["name"]) + (" †" if ext else "")
        bx, by = x + BAR_W / 2 + 4, TOP + PLOT_H + 14
        out.append(f'<text x="{bx}" y="{by}" font-size="13" text-anchor="end" transform="rotate(-50 {bx} {by})"{col("fg")}{cls("vlb-fg")}>{name}</text>')

    out.append(f'<line x1="{LEFT}" x2="{width - RIGHT}" y1="{TOP + PLOT_H}" y2="{TOP + PLOT_H}" stroke-width="1.5"{stroke("axis")}{cls("vlb-axis")}/>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    fig = ROOT / "docs" / "figures"
    (fig / "leaderboard-light.svg").write_text(render("light"))
    (fig / "leaderboard-dark.svg").write_text(render("dark"))
    inline = re.sub(r'(<svg[^>]*?) width="\d+" height="\d+"',
                    r'\1 style="width:100%;height:auto;display:block"', render(None), count=1)
    page = ROOT / "docs" / "index.html"
    html = page.read_text()
    start = "<!-- LEADERBOARD-CHART:START (generated by leaderboard/make_chart.py) -->\n"
    end = "<!-- LEADERBOARD-CHART:END -->"
    a, b = html.index(start) + len(start), html.index(end)
    page.write_text(html[:a] + inline + html[b:])
    print("wrote", fig / "leaderboard-light.svg", fig / "leaderboard-dark.svg")

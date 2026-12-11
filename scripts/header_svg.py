"""プロフィールのヘッダー（動く SVG）を、明るい表示用と暗い表示用の2枚つくる。

使い方: python scripts/header_svg.py <フォントのフォルダ>
フォントのフォルダには Murecho.ttf（可変）、ZenBold.ttf、ZenReg.ttf を置く（どれも OFL）。
"""

import base64
import io
import sys
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(sys.argv[1])

W, H, PAD = 1200, 404, 48
NAME = "田口 雄大"
ROMAN = "Yudai Taguchi"
SIDE = ["大阪公立大学 工学部 情報工学科 2年", "2025年4月から2026年12月までの記録"]
PHRASES = [
    "Affectify で、大学の生成 AI チャットを開発しています",
    "AI の学生団体 OIF の代表をしています",
    "Noema に、AI と開発の記事を33本書きました",
]
MONTHS = 21  # 2025-04 〜 2026-12
TICKS = [(0, "2025.04"), (3, "07"), (6, "10"), (9, "2026.01"), (12, "04"), (15, "07"), (18, "10")]
LANES = [
    ("仕事", "work", [(12, 20)]),
    ("団体", "club", [(8, 20)]),
    ("つくったもの", "make", [(4, 7), (9, 9), (16, 16), (18, 19)]),
    ("勉強と執筆", "learn", [(0, 0), (10, 10), (17, 20)]),
]
THEMES = {
    "light": dict(paper="#f5f7fa", ink="#15181e", muted="#5f6570", rule="#cfd4dc",
                  work="#c4471f", club="#2448a6", make="#0b7f55", learn="#b88a12"),
    "dark": dict(paper="#0d1117", ink="#eef1f5", muted="#9aa2ad", rule="#2b313a",
                 work="#e8754f", club="#6f95ec", make="#3fb68b", learn="#e1b64a"),
}

TYPE_SIZE = 22
CYCLE = 12.0  # 3つの文で12秒


def subset(path: Path, text: str, wght: int | None = None) -> tuple[str, TTFont]:
    font = TTFont(path)
    if wght is not None:
        font = instantiateVariableFont(font, {"wght": wght})
    opts = Options()
    opts.flavor = "woff"
    opts.layout_features = ["*"]
    sub = Subsetter(options=opts)
    sub.populate(text=text)
    sub.subset(font)
    buf = io.BytesIO()
    font.save(buf)
    measure = TTFont(io.BytesIO(buf.getvalue()))
    return base64.b64encode(buf.getvalue()).decode(), measure


def width(font: TTFont, text: str, size: float) -> float:
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]
    upm = font["head"].unitsPerEm
    return sum(hmtx[cmap[ord(c)]][0] for c in text if ord(c) in cmap) * size / upm


def build(theme: str) -> str:
    c = THEMES[theme]
    reg_text = ROMAN + "".join(SIDE) + "".join(PHRASES) + "".join(t for _, t in TICKS)
    disp_b64, _ = subset(FONTS / "Murecho.ttf", NAME, wght=800)
    bold_b64, _ = subset(FONTS / "ZenBold.ttf", "".join(name for name, _, _ in LANES))
    reg_b64, reg = subset(FONTS / "ZenReg.ttf", reg_text)

    x0, x1 = PAD + 112, W - PAD
    col = (x1 - x0) / MONTHS
    chart_top = 226
    lane_h = 36

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="田口雄大。2025年4月から2026年12月までの、仕事・団体・つくったもの・勉強と執筆の年表">']
    css = f"""
@font-face{{font-family:D;src:url(data:font/woff;base64,{disp_b64}) format("woff")}}
@font-face{{font-family:B;src:url(data:font/woff;base64,{bold_b64}) format("woff")}}
@font-face{{font-family:R;src:url(data:font/woff;base64,{reg_b64}) format("woff")}}
.name{{font:800 64px D;fill:{c['ink']};letter-spacing:.01em}}
.roman{{font:18px R;fill:{c['muted']}}}
.side{{font:16px R;fill:{c['muted']}}}
.tick{{font:12px R;fill:{c['muted']}}}
.lane{{font:14px B;fill:{c['ink']}}}
.type{{font:{TYPE_SIZE}px R;fill:{c['ink']}}}
.bar{{transform-box:fill-box;transform-origin:left center;animation:grow 1.2s cubic-bezier(.16,1,.3,1) both}}
@keyframes grow{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
.caret{{animation:blink 1s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
"""
    phrase_css = []
    per = CYCLE / len(PHRASES)
    for i, p in enumerate(PHRASES):
        n = len(p)
        w = width(reg, p, TYPE_SIZE)
        a, b = i * per / CYCLE * 100, (i + 1) * per / CYCLE * 100
        typed = a + (b - a) * 0.45
        hold = a + (b - a) * 0.92
        phrase_css.append(
            f"@keyframes s{i}{{0%,{a:.2f}%{{transform:scaleX(0)}}{typed:.2f}%,{hold:.2f}%{{transform:scaleX(1)}}"
            f"{b:.2f}%,100%{{transform:scaleX(0)}}}}"
            f".s{i}{{transform-box:fill-box;transform-origin:left center;"
            f"animation:s{i} {CYCLE}s steps(1,end) infinite}}"
            f"@keyframes c{i}{{0%,{a:.2f}%{{transform:translateX(0)}}{typed:.2f}%,{hold:.2f}%{{transform:translateX({w:.1f}px)}}"
            f"{b:.2f}%,100%{{transform:translateX(0)}}}}"
            f"@keyframes v{i}{{0%,{a:.2f}%{{opacity:0}}{a + 0.01:.2f}%,{b - 0.01:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}}}"
            f".g{i}{{animation:v{i} {CYCLE}s linear infinite}}"
        )
        # 文字単位に区切ったコマ送りにする
        steps = []
        for k in range(1, n + 1):
            pct = a + (typed - a) * k / n
            steps.append((pct, width(reg, p[:k], TYPE_SIZE) / w if w else 1))
        frames = "".join(f"{pct:.2f}%{{transform:scaleX({s:.4f})}}" for pct, s in steps)
        cframes = "".join(f"{pct:.2f}%{{transform:translateX({s * w:.1f}px)}}" for pct, s in steps)
        phrase_css[-1] = (
            f"@keyframes s{i}{{0%,{a:.2f}%{{transform:scaleX(0)}}{frames}{hold:.2f}%{{transform:scaleX(1)}}{b:.2f}%,100%{{transform:scaleX(0)}}}}"
            f".s{i}{{transform-box:fill-box;transform-origin:left center;animation:s{i} {CYCLE}s steps(1,end) infinite}}"
            f"@keyframes c{i}{{0%,{a:.2f}%{{transform:translateX(0)}}{cframes}{hold:.2f}%{{transform:translateX({w:.1f}px)}}{b:.2f}%,100%{{transform:translateX(0)}}}}"
            f".k{i}{{animation:c{i} {CYCLE}s steps(1,end) infinite}}"
            f"@keyframes v{i}{{0%,{a:.2f}%{{opacity:0}}{a + 0.01:.2f}%,{b - 0.01:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}}}"
            f".g{i}{{opacity:0;animation:v{i} {CYCLE}s steps(1,end) infinite}}"
        )
    css += "".join(phrase_css)
    css += ("@media (prefers-reduced-motion:reduce){.bar,.caret{animation:none}"
            + "".join(f".s{i},.k{i}{{animation:none}}" for i in range(len(PHRASES)))
            + ".g0{animation:none;opacity:1}" + "".join(f".g{i}{{animation:none}}" for i in range(1, len(PHRASES)))
            + "}")
    out.append(f"<style>{css}</style>")
    out.append(f'<rect width="{W}" height="{H}" fill="{c["paper"]}"/>')

    out.append(f'<text class="name" x="{PAD}" y="104">{NAME}</text>')
    out.append(f'<text class="roman" x="{PAD}" y="136">{ROMAN}</text>')
    for i, s in enumerate(SIDE):
        out.append(f'<text class="side" x="{W - PAD}" y="{100 + i * 28}" text-anchor="end">{s}</text>')

    ty = 188
    out.append("<defs>")
    for i, p in enumerate(PHRASES):
        w = width(reg, p, TYPE_SIZE)
        out.append(f'<clipPath id="cp{i}"><rect class="s{i}" x="{PAD}" y="{ty - 26}" width="{w + 2:.1f}" height="34"/></clipPath>')
    out.append("</defs>")
    for i, p in enumerate(PHRASES):
        out.append(f'<g class="g{i}"><text class="type" x="{PAD}" y="{ty}" clip-path="url(#cp{i})">{p}</text>'
                   f'<rect class="caret k{i}" x="{PAD + 2}" y="{ty - 21}" width="2" height="26" fill="{c["club"]}"/></g>')

    out.append(f'<line x1="{PAD}" x2="{W - PAD}" y1="{chart_top}" y2="{chart_top}" stroke="{c["ink"]}" stroke-width="1"/>')
    for m, label in TICKS:
        x = x0 + m * col
        out.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{chart_top + 8}" y2="{chart_top + 24}" stroke="{c["rule"]}"/>')
        out.append(f'<text class="tick" x="{x + 5:.1f}" y="{chart_top + 21}">{label}</text>')
    y = chart_top + 32
    out.append(f'<line x1="{PAD}" x2="{W - PAD}" y1="{y}" y2="{y}" stroke="{c["rule"]}"/>')
    delay = 0.0
    for name, key, bars in LANES:
        mid = y + lane_h / 2
        out.append(f'<rect x="{PAD}" y="{mid - 5}" width="10" height="10" fill="{c[key]}"/>')
        out.append(f'<text class="lane" x="{PAD + 18}" y="{mid + 5}">{name}</text>')
        for a, b in bars:
            out.append(f'<rect class="bar" style="animation-delay:{delay:.2f}s" x="{x0 + a * col:.1f}" y="{mid - 4}" '
                       f'width="{(b - a + 1) * col:.1f}" height="8" fill="{c[key]}"/>')
            delay += 0.12
        y += lane_h
        out.append(f'<line x1="{PAD}" x2="{W - PAD}" y1="{y}" y2="{y}" stroke="{c["rule"]}"/>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    for theme in THEMES:
        path = ROOT / "assets" / f"header-{theme}.svg"
        path.write_text(build(theme), encoding="utf-8")
        print(path.name, round(path.stat().st_size / 1024), "KB")

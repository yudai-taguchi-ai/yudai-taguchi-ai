"""プロフィールのヘッダー（動く SVG）を、明るい表示用と暗い表示用の2枚つくる。

使い方: python scripts/header_svg.py <フォントのフォルダ>
フォントのフォルダには Murecho.ttf（可変）と ZenReg.ttf を置く（どちらも OFL）。
絵は assets/drawing.jpg（自分で描いた海の絵）を使う。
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

W, H, PAD = 1200, 404, 8
BAND = 210
NAME = "田口 雄大"
ROMAN = "Yudai Taguchi"
SIDE = ["大阪公立大学 工学部 情報工学科 2年", "上の絵は自分で描いた海です"]
PHRASES = [
    "Affectify で、大学の生成 AI チャットを開発しています",
    "AI の学生団体 OIF の代表をしています",
    "Kaggle の ARC Prize 2026 で、チームで銀メダルを取りました",
    "Noema に、AI と開発の記事を33本書きました",
]
THEMES = {
    "light": dict(ink="#1f2328", muted="#59636e", caret="#2448a6"),
    "dark": dict(ink="#f0f3f6", muted="#9198a1", caret="#6f95ec"),
}
TYPE_SIZE = 22
PER = 4.5
CYCLE = PER * len(PHRASES)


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
    return base64.b64encode(buf.getvalue()).decode(), TTFont(io.BytesIO(buf.getvalue()))


def width(font: TTFont, text: str, size: float) -> float:
    cmap, hmtx, upm = font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm
    return sum(hmtx[cmap[ord(c)]][0] for c in text if ord(c) in cmap) * size / upm


def typing_css(reg: TTFont) -> str:
    css = []
    for i, p in enumerate(PHRASES):
        w = width(reg, p, TYPE_SIZE)
        a, b = i * PER / CYCLE * 100, (i + 1) * PER / CYCLE * 100
        typed = a + (b - a) * 0.45
        hold = a + (b - a) * 0.93
        steps = [(a + (typed - a) * k / len(p), width(reg, p[:k], TYPE_SIZE)) for k in range(1, len(p) + 1)]
        clip = "".join(f"{pct:.2f}%{{transform:scaleX({x / w:.4f})}}" for pct, x in steps)
        move = "".join(f"{pct:.2f}%{{transform:translateX({x:.1f}px)}}" for pct, x in steps)
        css.append(
            f"@keyframes s{i}{{0%,{a:.2f}%{{transform:scaleX(0)}}{clip}{hold:.2f}%{{transform:scaleX(1)}}{b:.2f}%,100%{{transform:scaleX(0)}}}}"
            f".s{i}{{transform-box:fill-box;transform-origin:left center;animation:s{i} {CYCLE}s steps(1,end) infinite}}"
            f"@keyframes c{i}{{0%,{a:.2f}%{{transform:translateX(0)}}{move}{hold:.2f}%{{transform:translateX({w:.1f}px)}}{b:.2f}%,100%{{transform:translateX(0)}}}}"
            f".k{i}{{animation:c{i} {CYCLE}s steps(1,end) infinite}}"
            f"@keyframes v{i}{{0%,{a:.2f}%{{opacity:0}}{a + 0.01:.2f}%,{b - 0.01:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}}}"
            f".g{i}{{opacity:0;animation:v{i} {CYCLE}s steps(1,end) infinite}}"
        )
    reduce = (".caret{animation:none}" + "".join(f".s{i},.k{i},.g{i}{{animation:none}}" for i in range(len(PHRASES)))
              + ".g0{opacity:1}")
    return "".join(css) + f"@media (prefers-reduced-motion:reduce){{{reduce}}}"


def build(theme: str, drawing_b64: str) -> str:
    c = THEMES[theme]
    disp_b64, _ = subset(FONTS / "Murecho.ttf", NAME, wght=800)
    reg_b64, reg = subset(FONTS / "ZenReg.ttf", ROMAN + "".join(SIDE) + "".join(PHRASES))

    css = (
        f'@font-face{{font-family:D;src:url(data:font/woff;base64,{disp_b64}) format("woff")}}'
        f'@font-face{{font-family:R;src:url(data:font/woff;base64,{reg_b64}) format("woff")}}'
        f".name{{font:800 60px D;fill:{c['ink']};letter-spacing:.01em}}"
        f".roman{{font:18px R;fill:{c['muted']}}}"
        f".side{{font:15px R;fill:{c['muted']}}}"
        f".type{{font:{TYPE_SIZE}px R;fill:{c['ink']}}}"
        ".band{animation:rise 1.4s cubic-bezier(.16,1,.3,1) both}"
        "@keyframes rise{from{opacity:0}to{opacity:1}}"
        ".caret{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
        + typing_css(reg)
        + "@media (prefers-reduced-motion:reduce){.band{animation:none}}"
    )
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="田口雄大。自分で描いた海の絵と、いまやっていること">',
        f"<style>{css}</style>",
        f'<defs><clipPath id="band"><rect x="{PAD}" y="0" width="{W - PAD * 2}" height="{BAND}" rx="6"/></clipPath>',
    ]
    ty = 372
    for i, p in enumerate(PHRASES):
        w = width(reg, p, TYPE_SIZE)
        out.append(f'<clipPath id="cp{i}"><rect class="s{i}" x="{PAD}" y="{ty - 26}" width="{w + 2:.1f}" height="34"/></clipPath>')
    out.append("</defs>")
    out.append(
        f'<image class="band" x="{PAD}" y="0" width="{W - PAD * 2}" height="{BAND}" preserveAspectRatio="xMidYMid slice" '
        f'clip-path="url(#band)" href="data:image/jpeg;base64,{drawing_b64}"/>'
    )
    out.append(f'<text class="name" x="{PAD}" y="{BAND + 78}">{NAME}</text>')
    out.append(f'<text class="roman" x="{PAD}" y="{BAND + 110}">{ROMAN}</text>')
    for i, s in enumerate(SIDE):
        out.append(f'<text class="side" x="{W - PAD}" y="{BAND + 50 + i * 26}" text-anchor="end">{s}</text>')
    for i, p in enumerate(PHRASES):
        out.append(
            f'<g class="g{i}"><text class="type" x="{PAD}" y="{ty}" clip-path="url(#cp{i})">{p}</text>'
            f'<rect class="caret k{i}" x="{PAD + 2}" y="{ty - 21}" width="2" height="26" fill="{c["caret"]}"/></g>'
        )
    out.append("</svg>")
    return "\n".join(out)


def drawing() -> str:
    from PIL import Image

    im = Image.open(ROOT / "assets" / "drawing.jpg").convert("RGB")
    w, h = im.size
    band_h = round(w * BAND / (W - PAD * 2))
    top = round(h * 0.36) - band_h // 2
    im = im.crop((0, max(top, 0), w, max(top, 0) + band_h))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80, optimize=True, progressive=True)
    return base64.b64encode(buf.getvalue()).decode()


if __name__ == "__main__":
    band = drawing()
    for theme in THEMES:
        path = ROOT / "assets" / f"header-{theme}.svg"
        path.write_text(build(theme, band), encoding="utf-8")
        print(path.name, round(path.stat().st_size / 1024), "KB")

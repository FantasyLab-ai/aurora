#!/usr/bin/env python3
"""Turn the FIA redlined regulations PDF into clean "as-amended" text.

The FIA publishes each issue as a redline: superseded wording stays in the PDF
with a strike-through, new wording sits next to it.  A plain text dump therefore
reads "3000MJ/h 3150MJ/h" and you cannot tell which number is in force.

Strike-throughs are drawn as thin filled rectangles through the vertical middle
of the glyphs (underlines sit at the baseline).  We drop every glyph crossed by
such a rectangle and emit what is left.

    python tools/regs_extract.py regs/source/section_c.pdf regs/source/section_c_clean.txt
"""
import sys
import pdfplumber


def struck_filter(page):
    bars = [r for r in page.rects if (r["bottom"] - r["top"]) < 2.0 and (r["x1"] - r["x0"]) > 2.0]

    def keep(obj):
        if obj["object_type"] != "char":
            return True
        h = obj["bottom"] - obj["top"]
        xc = 0.5 * (obj["x0"] + obj["x1"])
        lo, hi = obj["top"] + 0.30 * h, obj["top"] + 0.72 * h
        for r in bars:
            yc = 0.5 * (r["top"] + r["bottom"])
            if r["x0"] - 0.5 <= xc <= r["x1"] + 0.5 and lo <= yc <= hi:
                return False
        return True

    return keep


def main(src, dst):
    out = []
    with pdfplumber.open(src) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            clean = page.filter(struck_filter(page))
            out.append(f"\n<<<PAGE {i}>>>\n" + (clean.extract_text(layout=False) or ""))
    with open(dst, "w") as fh:
        fh.write("\n".join(out))
    print(f"{len(out)} pages -> {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:3])

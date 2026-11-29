"""Build a Word document that follows the 2027 MCM/ICM school-selection template.

Template facts (read from the .docx the school issued):
  A4 21x29.7 cm, margins L/R 3.2 cm, T/B 2.5 cm
  Title 18 pt bold, Abstract 14 pt, Key words 14 pt, Contents 18 pt
  Level-1 headings 18 pt bold, Roman numerals ("I. Introduction")
  Level-2 headings 14 pt bold, "1.1 ..."
  Level-3 headings 12 pt bold
  Body 12 pt, Times New Roman

Math: display equations are rendered by matplotlib mathtext to PNG at 300 dpi;
inline math uses Unicode plus real sub/superscript runs, written in the source as
X_{sub} and X^{sup}.
"""
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

LATIN = "Times New Roman"
EAST = "宋体"
EQ_DIR = os.path.join("build", "eq")
os.makedirs(EQ_DIR, exist_ok=True)

_eq_counter = [0]


def _set_run_font(run, size=12, bold=None, italic=None, name=LATIN, ea=None):
    run.font.name = name
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    rf.set(qn("w:ascii"), name)
    rf.set(qn("w:hAnsi"), name)
    rf.set(qn("w:eastAsia"), ea or EAST)


def _shade(cell, hexcolor="F2F2F2"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def _borders(table, sz=2):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "808080")
        borders.append(el)
    tblPr.append(borders)


def _no_borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        borders.append(el)
    tblPr.append(borders)


class Paper:
    def __init__(self, path=None):
        if path:
            self.doc = docx.Document(path)
        else:
            self.doc = docx.Document()
        sec = self.doc.sections[0]
        sec.page_width = Cm(21)
        sec.page_height = Cm(29.7)
        sec.left_margin = Cm(3.2)
        sec.right_margin = Cm(3.2)
        sec.top_margin = Cm(2.5)
        sec.bottom_margin = Cm(2.5)
        # 让 Word 打开时更新目录域
        settings = self.doc.settings.element
        if settings.find(qn("w:updateFields")) is None:
            uf = OxmlElement("w:updateFields")
            uf.set(qn("w:val"), "true")
            settings.append(uf)

    # ---------- 段落 ----------
    def _para(self, align=None, space_before=0, space_after=0, line=None,
              first_indent=None, keep_next=False):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        if align is not None:
            p.alignment = align
        pf.space_before = Pt(space_before)
        pf.space_after = Pt(space_after)
        if line:
            pf.line_spacing = line
        if first_indent is not None:
            pf.first_line_indent = Cm(first_indent)
        if keep_next:
            pf.keep_with_next = True
        return p

    def rich(self, p, text, size=12, bold=None, italic=None):
        """写一段带 _{下标} 和 ^{上标} 的文本。"""
        pos = 0
        for m in re.finditer(r"([_^])\{([^}]*)\}", text):
            if m.start() > pos:
                r = p.add_run(text[pos:m.start()])
                _set_run_font(r, size, bold, italic)
            r = p.add_run(m.group(2))
            _set_run_font(r, size, bold, italic)
            if m.group(1) == "_":
                r.font.subscript = True
            else:
                r.font.superscript = True
            pos = m.end()
        if pos < len(text):
            r = p.add_run(text[pos:])
            _set_run_font(r, size, bold, italic)
        return p

    def body(self, text, size=12, indent=True, space_after=3, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
        p = self._para(align=align, space_after=space_after, line=1.28,
                       first_indent=(0.74 if indent else None))
        return self.rich(p, text, size=size)

    def title(self, text, size=18, space_after=6):
        p = self._para(align=WD_ALIGN_PARAGRAPH.CENTER, space_after=space_after)
        self.rich(p, text, size=size, bold=True)
        return p

    def _heading(self, style, text, size, space_before, space_after):
        p = self.doc.add_paragraph(style=style)
        pf = p.paragraph_format
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.space_before = Pt(space_before)
        pf.space_after = Pt(space_after)
        pf.keep_with_next = True
        pf.line_spacing = 1.1
        self.rich(p, text, size=size, bold=True)
        for r in p.runs:
            r.font.color.rgb = RGBColor(0, 0, 0)
            rpr = r._element.get_or_add_rPr()
            rf = rpr.find(qn("w:rFonts"))
            if rf is not None:
                rf.set(qn("w:eastAsia"), "黑体")
        return p

    def h1(self, numeral, text):
        return self._heading("Heading 1", f"{numeral}. {text}" if numeral else text, 18, 14, 6)

    def h2(self, number, text):
        return self._heading("Heading 2", f"{number} {text}" if number else text, 14, 10, 4)

    def h3(self, text):
        return self._heading("Heading 3", text, 12, 8, 3)

    def label(self, text, size=14, bold=False):
        """Abstract: / Key words: 这类标签段。"""
        p = self._para(align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=4, line=1.35)
        self.rich(p, text, size=size, bold=bold)
        return p

    def keywords(self, text, size=12):
        p = self._para(align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=4, line=1.28)
        r = p.add_run("Key words: ")
        _set_run_font(r, size, bold=True)
        self.rich(p, text, size=size)
        p.paragraph_format.keep_together = True
        return p

    def note(self, text, size=10.5):
        """【读懂这里】注释块：左侧竖线 + 浅灰底 + 深灰字。"""
        p = self._para(align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=2,
                       space_after=7, line=1.25)
        pf = p.paragraph_format
        pf.left_indent = Cm(0.45)
        pPr = p._p.get_or_add_pPr()
        pbdr = OxmlElement("w:pBdr")
        left = OxmlElement("w:left")
        left.set(qn("w:val"), "single")
        left.set(qn("w:sz"), "18")
        left.set(qn("w:space"), "6")
        left.set(qn("w:color"), "9E9E9E")
        pbdr.append(left)
        pPr.append(pbdr)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F7F7F7")
        pPr.append(shd)
        self.rich(p, text, size=size)
        for r in p.runs:
            r.font.color.rgb = RGBColor(0x40, 0x40, 0x40)
        return p

    # ---------- 公式 ----------
    @staticmethod
    def _normalize(latex):
        import re as _re
        out = _re.sub(r'\\ge(?![a-zA-Z])', r'\\geq', latex)
        out = _re.sub(r'\\le(?![a-zA-Z])', r'\\leq', out)
        return out

    def eq(self, latex, number=None, size=14):
        _eq_counter[0] += 1
        idx = _eq_counter[0]
        png = os.path.join(EQ_DIR, f"eq{idx:03d}.png")
        latex = self._normalize(latex)
        fig = plt.figure(figsize=(0.01, 0.01))
        try:
            fig.text(0, 0, f"${latex}$", fontsize=size)
            fig.savefig(png, dpi=300, bbox_inches="tight", pad_inches=0.02,
                        transparent=True)
        except Exception as e:
            plt.close(fig)
            fig = plt.figure(figsize=(0.01, 0.01))
            safe = re.sub(r"\\[a-zA-Z]+", "", latex)[:160]
            fig.text(0, 0, safe, fontsize=size - 1)
            fig.savefig(png, dpi=300, bbox_inches="tight", pad_inches=0.02,
                        transparent=True)
            print(f"  [eq {idx}] FALLBACK: {str(e).splitlines()[-1][:70]}")
        finally:
            plt.close(fig)

        from PIL import Image
        w_px, h_px = Image.open(png).size
        width_cm = min(w_px / 300 * 2.54, 11.6)

        t = self.doc.add_table(rows=1, cols=2)
        _no_borders(t)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        c0, c1 = t.rows[0].cells
        c0.width = Cm(12.9)
        c1.width = Cm(1.7)
        for cell in (c0, c1):
            tcPr = cell._tc.get_or_add_tcPr()
            mar = OxmlElement("w:tcMar")
            for side in ("top", "bottom", "left", "right"):
                el = OxmlElement(f"w:{side}")
                el.set(qn("w:w"), "0")
                el.set(qn("w:type"), "dxa")
                mar.append(el)
            tcPr.append(mar)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0.paragraph_format.space_before = Pt(3)
        p0.paragraph_format.space_after = Pt(3)
        p0.add_run().add_picture(png, width=Cm(width_cm))
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p1.paragraph_format.space_before = Pt(3)
        p1.paragraph_format.space_after = Pt(3)
        if number is not None:
            r = p1.add_run(f"({number})")
            _set_run_font(r, 12)
        return t

    # ---------- 图 ----------
    def figure(self, path, caption, width_cm=13.0):
        p = self._para(align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=2, keep_next=True)
        p.add_run().add_picture(path, width=Cm(width_cm))
        _set_run_font(p.runs[-1], 12)
        cap = self._para(align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
        self.rich(cap, caption, size=10.5)
        return p

    # ---------- 表 ----------
    def table(self, caption, headers, rows, widths=None, font=None, align_right=None,
              header_rule=True):
        if font is None:
            ncol = len(headers)
            font = 9.5 if ncol <= 4 else (8.5 if ncol <= 6 else 8.0)
        cap = self._para(align=WD_ALIGN_PARAGRAPH.CENTER, space_before=8, space_after=3, keep_next=True)
        self.rich(cap, caption, size=10.5)
        t = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        _borders(t, sz=2)
        from docx.enum.table import WD_ALIGN_VERTICAL
        for row in t.rows:
            trPr = row._tr.get_or_add_trPr()
            cant = OxmlElement("w:cantSplit")
            trPr.append(cant)
            for c in row.cells:
                c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        for j, h in enumerate(headers):
            cell = t.cell(0, j)
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            self.rich(p, h, size=font, bold=True)
            _shade(cell, "F2F2F2")
        for i, row in enumerate(rows, start=1):
            for j, v in enumerate(row):
                cell = t.cell(i, j)
                cell.text = ""
                p = cell.paragraphs[0]
                long_text = len(str(v)) > 22
                if align_right and align_right[j]:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                elif j == 0 or long_text:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                else:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                self.rich(p, str(v), size=font)
        if widths:
            t.autofit = False
            tblPr = t._tbl.tblPr
            layout = OxmlElement("w:tblLayout")
            layout.set(qn("w:type"), "fixed")
            tblPr.append(layout)
            for j, w in enumerate(widths):
                for row in t.rows:
                    row.cells[j].width = Cm(w)
        # 表后不再补空段落：表正好排满页时，空段落会单独占一页，
        # 再叠加下一节的 page_break_before 就变成整页空白。
        return t

    def add_page_numbers(self, size=10.5):
        sec = self.doc.sections[0]
        footer = sec.footer
        footer.is_linked_to_previous = False
        p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("— ")
        _set_run_font(r, size)
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), "PAGE")
        rr = OxmlElement("w:r")
        tt = OxmlElement("w:t")
        tt.text = "1"
        rr.append(tt)
        fld.append(rr)
        p._p.append(fld)
        r = p.add_run(" —")
        _set_run_font(r, size)

    def page_break(self):
        self.doc.add_page_break()

    def toc_field(self):
        # 预定义 TOC 样式，Word 生成目录时会沿用（11 pt，紧凑）
        from docx.enum.style import WD_STYLE_TYPE
        for name, size, indent in (("TOC 1", 10.5, 0.0), ("TOC 2", 10.5, 0.6)):
            try:
                st = self.doc.styles[name]
            except KeyError:
                st = self.doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            st.base_style = self.doc.styles["Normal"]
            st.font.size = Pt(size)
            st.font.name = LATIN
            st.paragraph_format.space_before = Pt(0)
            st.paragraph_format.space_after = Pt(0)
            st.paragraph_format.line_spacing = 1.0
            st.paragraph_format.left_indent = Cm(indent)

        p = self._para(align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
        p.paragraph_format.page_break_before = True
        r = p.add_run("Contents")
        _set_run_font(r, 18, bold=True)
        p2 = self.doc.add_paragraph()
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), r'TOC \o "1-2" \h \z \u')
        run = OxmlElement("w:r")
        t = OxmlElement("w:t")
        t.text = "右键此处选择「更新域」以生成目录。"
        run.append(t)
        fld.append(run)
        p2._p.append(fld)

    def save(self, path):
        self.doc.save(path)
        return path

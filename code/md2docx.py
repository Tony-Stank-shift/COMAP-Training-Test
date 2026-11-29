"""Markdown-lite -> Word, using the school template's look.

Supported block syntax (one per paragraph, blank line separates):
  #  I. Introduction            -> Heading 1 (18 pt bold)
  ## 1.1 The Situation          -> Heading 2 (14 pt bold)
  ### Terms and Symbols         -> Heading 3 (12 pt bold)
  $$ latex $$ (1)               -> display equation, rendered to PNG
  TABLE: Table 3: caption       -> next lines are | a | b | rows
  FIG: path/to.png | Figure 1: caption | 13.0
  PAGEBREAK
  TOC
  ABSTRACT / KEYWORDS labels are written as "**Abstract:**" on their own line
Everything else is body text.  Inline math uses _{sub} and ^{sup}.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx_builder import Paper


def _split_row(line):
    """按 | 切列，但 \\| 是转义的竖线，属于单元格内容。"""
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", body)]
    return cells


def build(md_path, docx_path, title_lines=None, first_page_extra=None):
    P = Paper()
    lines = open(md_path, encoding="utf-8").read().split("\n")
    i = 0
    n = len(lines)
    pending_break = [False]

    def next_nonempty(k):
        while k < n and not lines[k].strip():
            k += 1
        return k

    while i < n:
        raw = lines[i]
        s = raw.strip()
        if not s:
            i += 1
            continue

        if s.startswith("TITLE:"):
            P.title(s[len("TITLE:"):].strip())
            i += 1
            continue
        if s.startswith("SUBTITLE:"):
            P.title(s[len("SUBTITLE:"):].strip(), size=15.5, space_after=12)
            i += 1
            continue
        if s == "TOC":
            P.toc_field()
            i += 1
            continue
        if s == "PAGEBREAK":
            pending_break[0] = True
            i += 1
            continue

        if s.startswith("# "):
            para = P.h1("", s[2:].strip())
            if pending_break[0]:
                para.paragraph_format.page_break_before = True
                pending_break[0] = False
            i += 1
            continue
        if s.startswith("## "):
            P.h2("", s[3:].strip())
            i += 1
            continue
        if s.startswith("### "):
            P.h3(s[4:].strip())
            i += 1
            continue

        m = re.match(r"^\$\$(.*?)\$\$\s*(?:\((\d+|[A-Z]\d*)\))?\s*$", s)
        if m:
            P.eq(m.group(1).strip(), m.group(2))
            i += 1
            continue

        if s.startswith("KEYWORDS:"):
            P.keywords(s[len("KEYWORDS:"):].strip())
            i += 1
            continue

        if s.startswith("NOTE:"):
            buf = [s[len("NOTE:"):].strip()]
            i += 1
            while i < n:
                u = lines[i].strip()
                if (not u or u.startswith("#") or u.startswith("$$") or u.startswith("TABLE:")
                        or u.startswith("FIG:") or u.startswith("NOTE:") or u in ("PAGEBREAK", "TOC")):
                    break
                buf.append(u)
                i += 1
            P.note(" ".join(buf))
            continue

        if s.startswith("TABLE:"):
            caption = s[len("TABLE:"):].strip()
            i += 1
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                cells = _split_row(lines[i])
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    rows.append(cells)
                i += 1
            if rows:
                widths = None
                if rows[0] and rows[0][0].startswith("w:"):
                    widths = [float(x) for x in rows[0][0][2:].split(",")]
                    rows[0] = rows[0][1:]          # 只去掉宽度那一格，保留表头
                P.table(caption, rows[0], rows[1:], widths=widths)
            continue

        if s.startswith("FIG:"):
            parts = [x.strip() for x in s[len("FIG:"):].split("|")]
            path, caption = parts[0], parts[1] if len(parts) > 1 else ""
            width = float(parts[2]) if len(parts) > 2 else 13.0
            P.figure(path, caption, width)
            i += 1
            continue

        if pending_break[0]:
            P.page_break()
            pending_break[0] = False

        # 段落：合并连续的普通行
        buf = [s]
        i += 1
        while i < n:
            t = lines[i].strip()
            if (not t or t.startswith("#") or t.startswith("$$") or t.startswith("TABLE:")
                    or t.startswith("FIG:") or t in ("PAGEBREAK", "TOC")):
                break
            buf.append(t)
            i += 1
        text = " ".join(buf)
        if text.startswith("**") and text.endswith("**"):
            P.label(text.strip("*"), 14, bold=True)
        else:
            P.body(text)

    P.add_page_numbers()
    P.save(docx_path)
    return docx_path


def topage(docx_path, pdf_path):
    import win32com.client as win32
    src = os.path.abspath(docx_path)
    dst = os.path.abspath(pdf_path)
    if os.path.exists(dst):
        os.remove(dst)
    word = win32.Dispatch("Word.Application")
    word.Visible = False
    try:
        doc = word.Documents.Open(src)
        try:
            doc.Fields.Update()
            if doc.TablesOfContents.Count:
                doc.TablesOfContents(1).Update()
            # 目录样式收紧到 10.5 pt，让目录压在一页内
            for nm in ("TOC 1", "TOC 2", "TOC 3"):
                try:
                    st = doc.Styles(nm)
                    st.Font.Size = 10.5
                    st.ParagraphFormat.SpaceBefore = 0
                    st.ParagraphFormat.SpaceAfter = 0
                except Exception:
                    pass
            if doc.TablesOfContents.Count:
                doc.TablesOfContents(1).Update()
        except Exception:
            pass
        doc.Save()                      # 样式改动回存到 docx
        doc.SaveAs(dst, FileFormat=17)
        doc.Close(False)
    finally:
        word.Quit()
    return dst


if __name__ == "__main__":
    md, out = sys.argv[1], sys.argv[2]
    build(md, out)
    print("built", out)

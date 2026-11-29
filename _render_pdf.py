import sys, fitz
# usage: python _render_pdf.py file.pdf outprefix pages...
pdf = sys.argv[1]
prefix = sys.argv[2]
pages = [int(x) for x in sys.argv[3:]] or [1]
doc = fitz.open(pdf)
print("pages:", doc.page_count)
for p in pages:
    if 1 <= p <= doc.page_count:
        pix = doc[p-1].get_pixmap(dpi=170)
        out = f"{prefix}_{p}.png"
        pix.save(out)
        print("saved", out, pix.width, "x", pix.height)

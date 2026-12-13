"""Single column, real text, standard headings: the layout parsers read most reliably."""
import io
import re
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate

from .tailor import drop_weakest_bullet

TEMPLATES = {  # all single column with real text; they differ only in look and density
    "modern": {"font": "Helvetica", "bold": "Helvetica-Bold", "size": 9.5},
    "classic": {"font": "Times-Roman", "bold": "Times-Bold", "size": 10.5},
    "compact": {"font": "Helvetica", "bold": "Helvetica-Bold", "size": 8.8},
}
ORDERS = {"education": ["summary", "education", "skills", "experience", "projects", "achievements"],
          "skills": ["summary", "skills", "experience", "projects", "education", "achievements"]}
URL = re.compile(r"(?<![\w@.])((?:https?://)?(?:(?:[\w-]+\.)+(?:com|app|dev|io|in|org)/[\w./-]*[\w/]|[\w-]+\.(?:netlify|vercel)\.app))")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.\w+)+")


def _section(p, name):
    if name == "summary":
        yield "head", "Summary"
        yield "text", p["summary"]
    elif name == "education":
        yield "head", "Education"
        for e in p["education"]:
            yield "text", f'{e["school"]} | {e["dates"]}'
            yield "text", e["degree"] + (f' | CGPA: {e["cgpa"]}' if e.get("cgpa") else "")
    elif name == "skills":
        yield "head", "Technical Skills"
        for group, items in p["skills"].items():
            yield "text", f'{group}: {", ".join(items)}'
    elif name == "experience" and p.get("experience"):
        yield "head", "Experience"
        for x in p["experience"]:
            yield "bold", f'{x["title"]} - {x["company"]} | {x["dates"]}'
            for b in x["bullets"]:
                yield "bullet", b
    elif name == "projects":
        yield "head", "Projects"
        for pr in p["projects"]:
            yield "bold", pr["name"]
            yield "text", pr["tech"]
            if pr.get("links"):
                yield "text", " | ".join(pr["links"])
            for b in pr["bullets"]:
                yield "bullet", b
    elif name == "achievements" and p["achievements"]:
        yield "head", "Achievements and Certifications"
        for a in p["achievements"]:
            yield "bullet", a


def blocks(p):
    """(kind, text) pairs shared by the PDF, DOCX and LaTeX writers."""
    yield "name", p["name"]
    yield "contact", " | ".join(p["contact"])
    for name in ORDERS[p.get("order", "education")]:
        yield from _section(p, name)


def _linked(text):
    """Escapes for ReportLab and makes URLs and emails clickable; the visible text is unchanged."""
    t = escape(text)
    t = URL.sub(lambda m: f'<a href="{m[1] if m[1].startswith("http") else "https://" + m[1]}">{m[1]}</a>', t)
    return EMAIL.sub(lambda m: f'<a href="mailto:{m[0]}">{m[0]}</a>', t)


def _pdf_once(p):
    look = TEMPLATES[p.get("template", "modern")]
    size = look["size"]
    base = ParagraphStyle("base", fontName=look["font"], fontSize=size, leading=size * 1.24)
    name = ParagraphStyle("name", parent=base, fontName=look["bold"], fontSize=18, leading=22, alignment=1)
    contact = ParagraphStyle("contact", parent=base, alignment=1)
    head = ParagraphStyle("head", parent=base, fontName=look["bold"], fontSize=size + 1.5, leading=size + 3.5, spaceBefore=6)
    bold = ParagraphStyle("bold", parent=base, fontName=look["bold"])
    bullet = ParagraphStyle("bullet", parent=base, leftIndent=11, bulletIndent=2)
    buf, story = io.BytesIO(), []
    for kind, text in blocks(p):
        if kind == "name":
            story.append(Paragraph(escape(text), name))
        elif kind == "contact":
            story.append(Paragraph(_linked(text), contact))
        elif kind == "head":
            story += [Paragraph(escape(text.upper()), head), HRFlowable(width="100%", thickness=0.6, color="black", spaceAfter=3)]
        elif kind == "bold":
            story.append(Paragraph(escape(text), bold))
        elif kind == "bullet":
            story.append(Paragraph(_linked(text), bullet, bulletText="•"))
        else:
            story.append(Paragraph(_linked(text), base))
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=36, rightMargin=36, topMargin=30, bottomMargin=30,
                      title=f'{p["name"]} Resume', author=p["name"]).build(story)
    return buf.getvalue()


def pdf(p, jd):
    """Returns (pdf_bytes, page_count, bullets_dropped). Trims p in place until it fits one page."""
    dropped = 0
    while True:
        data = _pdf_once(p)
        pages = len(PdfReader(io.BytesIO(data)).pages)
        if pages == 1 or not drop_weakest_bullet(p, jd):
            return data, pages, dropped
        dropped += 1


def docx(p, path):
    look = TEMPLATES[p.get("template", "modern")]
    font = {"Helvetica": "Arial", "Times-Roman": "Times New Roman"}[look["font"]]
    size = look["size"] - 0.5  # Word sets lines looser than the PDF writer
    doc = Document()
    for s in doc.sections:
        s.page_width, s.page_height = Mm(210), Mm(297)
        s.left_margin = s.right_margin = Inches(0.5)
        s.top_margin = s.bottom_margin = Inches(0.4)
    for style, pts, before in (("Normal", size, 0), ("List Bullet", size, 0), ("Title", 18, 0), ("Heading 1", size + 1.5, 5)):
        st = doc.styles[style]
        st.font.name, st.font.size = font, Pt(pts)
        rfonts = st.element.get_or_add_rPr().get_or_add_rFonts()
        for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):  # theme fonts would override ours
            rfonts.attrib.pop(qn(f"w:{attr}"), None)
        fmt = st.paragraph_format
        fmt.space_before, fmt.space_after, fmt.line_spacing = Pt(before), Pt(0), 1.0
    for kind, text in blocks(p):
        if kind == "name":
            doc.add_heading(text, 0).alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif kind == "contact":
            doc.add_paragraph(text).alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif kind == "head":
            doc.add_heading(text, 1)
        elif kind == "bullet":
            doc.add_paragraph(text, style="List Bullet")
        else:
            run = doc.add_paragraph().add_run(text)
            run.bold = kind == "bold"
    doc.save(path)

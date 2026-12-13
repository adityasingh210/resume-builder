"""Editable .tex in the familiar one-column student style. Upload to Overleaf or compile with pdflatex."""
import re

from .render import blocks

_SPECIAL = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
            "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "|": r"\textbar{}",
            "<": r"\textless{}", ">": r"\textgreater{}"}

PREAMBLE = r"""\documentclass[a4paper,10pt]{article}
\usepackage[margin=0.5in]{geometry}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{enumitem,titlesec}
\usepackage[hidelinks]{hyperref}
\input{glyphtounicode}
\pdfgentounicode=1
\pagestyle{empty}
\setlength{\parindent}{0pt}
\titleformat{\section}{\large\scshape}{}{0em}{}[\titlerule]
\titlespacing*{\section}{0pt}{6pt}{4pt}
\setlist[itemize]{leftmargin=1.2em,itemsep=0pt,topsep=1pt,parsep=0pt}
\begin{document}
"""


def esc(text):
    return "".join(_SPECIAL.get(c, c) for c in text)


def tex(p):
    out, in_list = [PREAMBLE], False
    for kind, text in blocks(p):
        if kind == "bullet":
            if not in_list:
                out.append(r"\begin{itemize}")
                in_list = True
            out.append(r"\item " + esc(text))
            continue
        if in_list:
            out.append(r"\end{itemize}")
            in_list = False
        t = esc(text)
        if kind == "name":
            out.append(r"\begin{center}{\Huge\scshape " + t + r"}\\[3pt]")
        elif kind == "contact":
            out.append(r"\small " + t + r"\end{center}")
        elif kind == "head":
            out.append(r"\section{" + t + "}")
        elif kind == "bold":
            out.append(r"\textbf{" + t + r"}\par")
        else:
            out.append(t + r"\par")
    if in_list:
        out.append(r"\end{itemize}")
    out.append(r"\end{document}")
    return "\n".join(out) + "\n"

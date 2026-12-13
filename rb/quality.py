"""Writing checks a keyword score cannot see. Advice only, nothing is changed."""
import re

WEAK = ("worked on", "helped", "responsible for", "involved in", "participated in", "assisted")


def review(bullets):
    notes, starts = [], {}
    for b in bullets:
        short = b[:60] + ("..." if len(b) > 60 else "")
        low = b.lower().strip()
        if len(b) > 240:
            notes.append(f"Too long ({len(b)} characters), aim under 2 lines: {short}")
        if low.startswith(WEAK):
            notes.append(f"Weak opening, start with what you did: {short}")
        if re.match(r"(i|my|we)\b", low):
            notes.append(f"Drop 'I/we': {short}")
        if not re.search(r"\d", b):
            notes.append(f"No number. Add one only if you can defend it: {short}")
        first = low.split()[0] if low.split() else ""
        starts[first] = starts.get(first, 0) + 1
    notes += [f"'{w.title()}' starts {n} bullets; vary the verb." for w, n in starts.items() if n > 2]
    return notes


def bullets_of(text):
    """Bullet lines from an extracted resume, with wrapped lines joined."""
    out, open_ = [], False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(("•", "- ", "* ")):
            out.append(s.lstrip("•-* ").strip())
            open_ = True
        elif open_ and s and s[0].islower():
            out[-1] += " " + s
        else:
            open_ = False
    return out


def glued_words(text):
    """'withRSA' style joins mean a parser may miss the second word."""
    return sorted(set(re.findall(r"\b(?:with|and|for|via|using)[A-Z][A-Za-z0-9+]*", text)))

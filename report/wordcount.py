"""Approximate word count for a BI report, following BI's rules on what counts.

Not counted: cover, abstract, table of contents, figures, tables, equations, references and
everything after \\appendix. Counted: headings and body text. A citation counts as two words
(roughly "Author, year"), a cross-reference or number macro as one, an abbreviation (\\gls) as the
words it prints.

Usage: python wordcount.py [main.tex]  (from the folder that holds main.tex)
Files whose names contain "abstract" are skipped as the abstract.
"""
import re
import sys
from pathlib import Path

SKIP_ENVS = r"figure|table|tabular|equation|align|gather|multline|abstract|verbatim|thebibliography"
DROP_CMDS = (r"label|includegraphics|graphicspath|addbibresource|nocite|bibliographystyle|"
             r"bibliography|vspace|hspace|setcounter|input|include|floatnote")


def expand(path, root):
    """main.tex with every \\input{...} pasted in place, comments removed."""
    text = re.sub(r"(?<!\\)%.*", "", path.read_text(encoding="utf-8"))

    def paste(m):
        name = m.group(1)
        if "abstract" in name:
            return ""
        f = root / (name if name.endswith(".tex") else name + ".tex")
        return expand(f, root) if f.exists() else ""

    return re.sub(r"\\(?:input|include)\{([^}]*)\}", paste, text)


def number_macros(root):
    f = root / "tables" / "numbers.tex"
    return re.findall(r"\\newcommand\{\\(\w+)\}", f.read_text()) if f.exists() else []


def spell_abbreviations(text, body):
    """Replace \\gls{key} and friends with the words they print: long and short form at the first
    use (unless \\glsunset in the preamble), the short form after."""
    arg = r"\{((?:[^{}]|\{[^{}]*\})*)\}"
    abbrevs = {k: (s, l) for k, s, l in re.findall(r"\\newabbreviation\{(\w+)\}" + arg + arg, text)}
    used = set(re.findall(r"\\glsunset\{(\w+)\}", text))

    def words(m):
        cmd, key = m.groups()
        if key not in abbrevs:
            return " " + key + " "
        short, long = abbrevs[key]
        if cmd == "glsxtrshort":
            return f" {short} "
        if cmd == "glsxtrlong":
            return f" {long} "
        if cmd == "glsxtrfull" or key not in used:
            used.add(key)
            return f" {long} ({short}) "
        return f" {short} "

    return re.sub(r"\\(gls|Gls|glspl|Glspl|glsxtrshort|glsxtrlong|glsxtrfull)\{(\w+)\}", words, body)


def count(text, macros):
    for name in macros:
        text = re.sub(r"\\" + name + r"(\{\})?(?![A-Za-z])", " N ", text)
    text = re.sub(r"\\begin\{(" + SKIP_ENVS + r")\*?\}.*?\\end\{\1\*?\}", " ", text, flags=re.S)
    text = re.sub(r"\$\$.*?\$\$|\\\[.*?\\\]|\\\(.*?\\\)|(?<!\\)\$.*?(?<!\\)\$", " ", text, flags=re.S)
    text = re.sub(r"\\addcontentsline\{[^}]*\}\{[^}]*\}\{[^}]*\}", " ", text)
    text = re.sub(r"\\(?:" + DROP_CMDS + r")\*?(\[[^\]]*\])?\{[^}]*\}", " ", text)
    text = re.sub(r"\\[a-z]*cite[a-z]*\*?(\[[^\]]*\])*\{[^}]*\}", " Author year ", text)
    text = re.sub(r"\\(?:ref|eqref|autoref|pageref)\{[^}]*\}", " 1 ", text)
    text = re.sub(r"\\item\[([^\]]*)\]", r" \1 ", text)
    text = re.sub(r"\\[A-Za-z]+\*?(\[[^\]]*\])?", " ", text)
    text = re.sub(r"[{}~\\]", " ", text)
    return sum(1 for w in text.split() if re.search(r"[A-Za-z0-9]", w))


def main():
    main_tex = Path(sys.argv[1] if len(sys.argv) > 1 else "main.tex")
    root = main_tex.parent
    text = expand(main_tex, root)
    body = text.split(r"\begin{document}", 1)[-1]
    body = re.split(r"\\appendix|\\printbibliography|\\bibliography\{", body)[0]
    body = spell_abbreviations(text, body)
    macros = number_macros(root)

    # One count per \section, so the parts can be compared against any limits.
    parts = re.split(r"(\\section\*?\{[^}]*\})", body)
    total = 0
    print(f"{'Words':>6}  Section")
    for heading, content in zip(parts[1::2], parts[2::2]):
        n = count(heading + content, macros)
        total += n
        title = re.sub(r".*?\{(.*)\}", r"\1", heading)
        print(f"{n:6d}  {title}")
    print(f"{total:6d}  Total (approximate)")


if __name__ == "__main__":
    main()

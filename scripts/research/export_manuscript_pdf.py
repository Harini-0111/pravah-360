"""
Export docs/research/RESEARCH_MANUSCRIPT.md to a publication-formatted multi-page PDF
(docs/research/PRAVAH360_Research_Manuscript.pdf) using headless Chromium/Edge
rendering cleanly embedded 300-DPI figures, academic typography, and verification via pypdf.
"""
import html
import os
import re
import subprocess
import tempfile

from pypdf import PdfReader

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MD_PATH = os.path.join(BASE_DIR, "docs", "research", "RESEARCH_MANUSCRIPT.md")
RES_DIR = os.path.join(BASE_DIR, "docs", "research")
PDF_OUT = os.path.join(RES_DIR, "PRAVAH360_Research_Manuscript.pdf")

BROWSER_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def inline_md(s: str) -> str:
    s = html.escape(s)
    # Links [text](url)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    # Bold **...** and Italic *...*
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    # Inline code `...`
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    # Clean basic LaTeX inline symbols inside $...$ into clean HTML/Unicode math
    def _math(m):
        expr = m.group(1)
        expr = re.sub(r"\\text\{([^}]*)\}", r"\1", expr)
        expr = expr.replace("{:}", ":")
        expr = expr.replace(r"^\circ", "°").replace(r"\circ", "°")
        expr = expr.replace(r"\km^2", "km²")
        expr = expr.replace(r"\%", "%").replace(r"\pm", "±").replace(r"\times", "×")
        expr = expr.replace(r"\approx", "≈").replace(r"\in", "∈").replace(r"\ge", "≥").replace(r"\le", "≤")
        expr = expr.replace(r"\Delta", "Δ").replace(r"\alpha", "α").replace(r"\ln", "ln")
        expr = re.sub(r"\^\{([^}]+)\}", r"<sup>\1</sup>", expr)
        expr = re.sub(r"_\{([^}]+)\}", r"<sub>\1</sub>", expr)
        expr = re.sub(r"\^([0-9-]+)", r"<sup>\1</sup>", expr)
        expr = re.sub(r"_([A-Za-z0-9]+)", r"<sub>\1</sub>", expr)
        expr = expr.replace("{", "").replace("}", "")
        return f'<span class="math">{expr}</span>'
    s = re.sub(r"\$([^$]+)\$", _math, s)
    return s


def md_to_html(md_text: str) -> str:
    lines = md_text.splitlines()
    out = []
    i = 0
    in_ul = False
    in_ol = False

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()

        if not stripped:
            close_lists()
            i += 1
            continue

        if stripped == "---":
            close_lists()
            out.append("<hr/>")
            i += 1
            continue

        # Image: ![alt](path) + optional italic caption on next line
        img_m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if img_m:
            close_lists()
            alt, rel_path = img_m.group(1), img_m.group(2)
            abs_img = os.path.abspath(os.path.join(RES_DIR, rel_path)).replace("\\", "/")
            caption = ""
            if i + 1 < len(lines) and lines[i + 1].strip().startswith("*") and lines[i + 1].strip().endswith("*"):
                caption = lines[i + 1].strip().strip("*")
                i += 1
            out.append(
                f'<figure><img src="file:///{abs_img}" alt="{html.escape(alt)}" />'
                + (f"<figcaption>{inline_md(caption)}</figcaption>" if caption else "")
                + "</figure>"
            )
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|---"):
            close_lists()
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            tbl = ["<table><thead><tr>" + "".join(f"<th>{inline_md(h)}</th>" for h in headers) + "</tr></thead><tbody>"]
            for row in rows:
                tbl.append("<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in row) + "</tr>")
            tbl.append("</tbody></table>")
            out.append("\n".join(tbl))
            continue

        # Headings
        if stripped.startswith("# "):
            close_lists()
            out.append(f"<h1>{inline_md(stripped[2:])}</h1>")
            i += 1
            continue
        if stripped.startswith("## "):
            close_lists()
            out.append(f"<h2>{inline_md(stripped[3:])}</h2>")
            i += 1
            continue
        if stripped.startswith("### "):
            close_lists()
            out.append(f"<h3>{inline_md(stripped[4:])}</h3>")
            i += 1
            continue

        # Lists
        if stripped.startswith("- "):
            if not in_ul:
                close_lists()
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{inline_md(stripped[2:])}</li>")
            i += 1
            continue
        ol_m = re.match(r"^\d+\.\s+(.*)$", stripped)
        if ol_m:
            if not in_ol:
                close_lists()
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{inline_md(ol_m.group(1))}</li>")
            i += 1
            continue

        close_lists()
        out.append(f"<p>{inline_md(stripped)}</p>")
        i += 1

    close_lists()
    return "\n".join(out)


def build_pdf():
    with open(MD_PATH, "r", encoding="utf-8") as f:
        md_txt = f.read()

    body_html = md_to_html(md_txt)
    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>PRAVAH360 Research Manuscript</title>
<style>
  @page {{
    size: A4;
    margin: 18mm 17mm 19mm 17mm;
    @bottom-center {{ content: counter(page); font-family: 'Times New Roman', serif; font-size: 9pt; }}
  }}
  body {{
    font-family: 'Times New Roman', Georgia, serif;
    font-size: 10.5pt;
    line-height: 1.48;
    color: #111827;
    max-width: 100%;
    margin: 0;
  }}
  h1 {{ font-size: 15pt; line-height: 1.28; color: #0f172a; border-bottom: 1.5px solid #1e3a8a; padding-bottom: 8px; margin-top: 0; }}
  h2 {{ font-size: 12pt; color: #1e3a8a; margin-top: 16px; margin-bottom: 6px; border-bottom: 0.6px solid #cbd5e1; padding-bottom: 2px; page-break-after: avoid; }}
  h3 {{ font-size: 10.8pt; color: #1e293b; margin-top: 11px; margin-bottom: 4px; page-break-after: avoid; }}
  p {{ text-align: justify; margin: 5px 0 7px 0; }}
  ul, ol {{ margin: 4px 0 8px 0; padding-left: 20px; }}
  li {{ margin-bottom: 3px; text-align: justify; }}
  h2:last-of-type ~ ol li {{ text-align: left; overflow-wrap: anywhere; font-size: 9.5pt; line-height: 1.35; margin-bottom: 1.5px; }}
  a {{ color: #1d4ed8; text-decoration: none; }}
  code {{ font-family: Consolas, monospace; font-size: 8.8pt; background: #f1f5f9; padding: 1px 3px; border-radius: 2px; }}
  .math {{ font-style: italic; font-family: 'Times New Roman', serif; }}
  table {{ width: 100%; border-collapse: collapse; margin: 10px 0 12px 0; font-size: 8.3pt; page-break-inside: avoid; }}
  th, td {{ border: 0.6px solid #94a3b8; padding: 4px 5px; text-align: left; vertical-align: top; }}
  th {{ background: #f1f5f9; font-weight: bold; color: #0f172a; }}
  figure {{ margin: 10px 0 12px 0; text-align: center; page-break-inside: avoid; }}
  figure img {{ max-width: 96%; max-height: 145mm; height: auto; border: 0.5px solid #cbd5e1; }}
  figcaption {{ font-size: 8.8pt; font-style: italic; color: #334155; margin-top: 4px; text-align: center; }}
  a {{ color: #1d4ed8; text-decoration: none; }}
  hr {{ border: none; border-top: 0.6px solid #cbd5e1; margin: 10px 0; }}
</style>
</head>
<body>
{body_html}
</body>
</html>"""

    browser_exe = next((b for b in BROWSER_CANDIDATES if os.path.exists(b)), None)
    if not browser_exe:
        raise RuntimeError("No Chrome/Edge executable found for PDF rendering.")

    with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w", encoding="utf-8") as tf:
        tf.write(full_html)
        html_path = tf.name

    try:
        cmd = [
            browser_exe,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--print-to-pdf={PDF_OUT}",
            "--no-pdf-header-footer",
            f"file:///{html_path.replace(os.sep, '/')}",
        ]
        subprocess.run(cmd, check=True, timeout=60)
    finally:
        if os.path.exists(html_path):
            os.remove(html_path)

    reader = PdfReader(PDF_OUT)
    print(f"PDF generated: {PDF_OUT} | Pages={len(reader.pages)} | Size={os.path.getsize(PDF_OUT)//1024} KB")


if __name__ == "__main__":
    build_pdf()

"""Génère docs/rapport_final_ISO25010.pdf à partir du Markdown (Markdown -> HTML -> PDF via Edge/Playwright).

Usage : python tools/generer_pdf.py
"""

from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

RACINE = Path(__file__).resolve().parent.parent
SOURCE = RACINE / "docs" / "rapport_final_ISO25010.md"
HTML = RACINE / "docs" / "rapport_final_ISO25010.html"
PDF = RACINE / "docs" / "rapport_final_ISO25010.pdf"

CSS = """
@page { size: A4; margin: 16mm 14mm 18mm 14mm; }
body { font-family: 'Segoe UI', Calibri, Arial, sans-serif; font-size: 10.5pt; color: #1a1a1a;
       line-height: 1.45; }
h1 { font-size: 22pt; color: #1f3a68; border-bottom: 3px solid #7c5cff; padding-bottom: 6px;
     page-break-before: always; }
h1:first-of-type { page-break-before: avoid; }
h2 { font-size: 15pt; color: #1f3a68; margin-top: 22px; border-bottom: 1px solid #d0d7e2;
     padding-bottom: 3px; }
h3 { font-size: 12.5pt; color: #3b23b8; margin-top: 16px; }
h4 { font-size: 11pt; color: #333; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 14px; font-size: 9pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th { background: #1f3a68; color: #fff; text-align: left; padding: 5px 6px; }
td { border: 1px solid #d0d7e2; padding: 4px 6px; vertical-align: top; }
tr:nth-child(even) td { background: #f5f7fb; }
code { background: #f0f2f7; padding: 1px 4px; border-radius: 3px; font-size: 8.8pt; }
pre { background: #0f172a; color: #e2e8f0; padding: 10px; border-radius: 6px; font-size: 8.5pt;
      white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; color: inherit; }
img { max-width: 100%; max-height: 225mm; border: 1px solid #c9d1df; border-radius: 4px; display: block;
      margin: 8px auto 4px; }
.figure, p:has(> img) { page-break-inside: avoid; }
blockquote { border-left: 4px solid #7c5cff; margin: 8px 0; padding: 6px 12px; background: #f6f4ff; }
.page-titre { text-align: center; padding-top: 60mm; }
.page-titre h1 { border: none; font-size: 28pt; page-break-before: avoid; }
"""


def main():
    texte = SOURCE.read_text(encoding="utf-8")
    corps = markdown.markdown(texte, extensions=["tables", "fenced_code", "toc", "attr_list", "md_in_html"])
    page = f"""<!doctype html><html lang="fr"><head><meta charset="utf-8">
<title>Rapport final ISO/IEC 25010 – Bibliothèque</title><style>{CSS}</style></head>
<body>{corps}</body></html>"""
    HTML.write_text(page, encoding="utf-8")
    with sync_playwright() as p:
        nav = p.chromium.launch(channel="msedge")
        pg = nav.new_page()
        pg.goto(HTML.as_uri(), wait_until="networkidle")
        pg.pdf(path=str(PDF), format="A4", print_background=True, display_header_footer=True,
               header_template="<div></div>",
               footer_template=("<div style='font-size:8px;width:100%;text-align:center;color:#666'>"
                                "Rapport ISO/IEC 25010 – Bibliothèque · page <span class='pageNumber'></span>"
                                " / <span class='totalPages'></span></div>"),
               margin={"top": "16mm", "bottom": "18mm", "left": "14mm", "right": "14mm"})
        nav.close()
    print(f"PDF généré : {PDF} ({PDF.stat().st_size // 1024} Ko)")


if __name__ == "__main__":
    main()

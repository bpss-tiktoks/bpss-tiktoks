from pathlib import Path

p = Path(r"C:\tiktok-dl\app.py")
text = p.read_text(encoding="utf-8")

# Quita la linea huerfana .replace("__RENDER_URL__", RENDER_URL)
text = text.replace('.replace("__RENDER_URL__", RENDER_URL)\r\n', '')
text = text.replace('.replace("__RENDER_URL__", RENDER_URL)\n', '')

# Quita BOM invisible si quedo pegado tras """
text = text.replace('HTML_PAGE = """\ufeff', 'HTML_PAGE = """')

p.write_text(text, encoding="utf-8")
print("Linea 40 limpiada")

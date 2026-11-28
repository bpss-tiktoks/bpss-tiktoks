from pathlib import Path
import re

app_path = Path(r"C:\tiktok-dl\app.py")
html_path = Path(r"C:\tiktok-dl\templates\index.html")

backups = sorted(Path(r"C:\tiktok-dl").glob("backup_htmlpage_*/app.py"), reverse=True)
base_code = backups[0].read_text(encoding="utf-8") if backups else app_path.read_text(encoding="utf-8")

base_code = re.sub(r'(?ms)^HTML_PAGE\s*=\s*(?:"""|\'\'\').*?(?:"""|\'\'\')\s*\r?\n?', '', base_code)
base_code = re.sub(r'(?m)^local_ok = _nodo_local_disponible\(\)\r?\n(?:    .*\r?\n)+', '', base_code)

new_html = html_path.read_text(encoding="utf-8").replace('"""', '\\"\\"\\"')
html_block = f'HTML_PAGE = """{new_html}"""\n\n'

if "@app.route('/')" in base_code:
    final_code = base_code.replace("@app.route('/')", html_block + "@app.route('/')", 1)
else:
    final_code = html_block + base_code

app_path.write_text(final_code, encoding="utf-8")
print("OK: app.py actualizado")

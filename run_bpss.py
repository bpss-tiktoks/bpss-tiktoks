from app import app

client = app.test_client()
for path in ["/", "/v2", "/bpss-hd", "/tiktokdescargarvideoenhd.com"]:
    resp = client.get(path)
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    for label in ["Descargar Video HD", "Ver Fotos / Carrusel", "Bajar Fotos", "Carrusel a MP4", "Extraer Audio"]:
        assert label in html

assert client.post("/api/download", json={"url": "", "mode": "mp4"}).status_code == 400
assert client.post("/api/download", json={"url": "https://tiktok.com/test", "mode": "invalido"}).status_code == 400
assert client.get("/api/v2/inspect?url=https://example.com/test").status_code == 400
print("OK")

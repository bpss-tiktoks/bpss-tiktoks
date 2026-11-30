from app import app

client = app.test_client()

# Test root
r = client.get('/')
print('GET / ->', r.status_code)
body = r.get_data(as_text=True)
for label in ["Descargar Video HD", "Ver Fotos / Carrusel", "Bajar Fotos", "Carrusel a MP4", "Extraer Audio"]:
    print(f'   {label} ->', label in body)

# Test /bpss-hd
r = client.get('/bpss-hd')
print('GET /bpss-hd ->', r.status_code)
body = r.get_data(as_text=True)
for label in ["Descargar Video HD", "Ver Fotos / Carrusel", "Bajar Fotos", "Carrusel a MP4", "Extraer Audio"]:
    print(f'   {label} ->', label in body)

# Test POST /api/download action mp4 (invalid url)
r = client.post('/api/download', json={'url': 'https://www.tiktok.com/@tiktok/video/12345', 'action': 'mp4'})
print('POST /api/download (mp4) ->', r.status_code)
print(r.get_json())

# Test POST /api/download action audio (invalid url)
r = client.post('/api/download', json={'url': 'https://www.tiktok.com/@tiktok/video/12345', 'action': 'audio'})
print('POST /api/download (audio) ->', r.status_code)
print(r.get_json())

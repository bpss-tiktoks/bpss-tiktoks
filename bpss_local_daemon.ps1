$ErrorActionPreference = "Continue"
$WorkDir = "C:\tiktok-dl"
Set-Location $WorkDir

$env:PORT = "5000"
$env:FLASK_ENV = "production"
Remove-Item Env:RENDER -ErrorAction SilentlyContinue
Remove-Item Env:RENDER_EXTERNAL_URL -ErrorAction SilentlyContinue
Remove-Item Env:RENDER_SERVICE_ID -ErrorAction SilentlyContinue

while ($true) {
    try {
        python -m py_compile app.py wsgi.py 2>$null
        if ($LASTEXITCODE -eq 0) {
            python app.py
        }
    } catch {
        # Reintento automatico ante cualquier interrupcion
    }
    Start-Sleep -Seconds 2
}
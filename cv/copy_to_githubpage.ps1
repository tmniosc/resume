# Copy the English CV into the GitHub Pages clone (githubpage\ = github.com/tmniosc/resume).
#   cv_..._automationengineer.html -> githubpage\index.html
#   assets\ (fonts, photo)         -> githubpage\assets\
# Runs by itself at the end of export_pdf.ps1. It only copies: commit and push in githubpage\ yourself.
#
#   .\copy_to_githubpage.ps1

$src  = $PSScriptRoot
$dest = Join-Path $src 'githubpage'
$html = Join-Path $src 'cv_tranminhnhat_0366217737_automationengineer.html'

if (-not (Test-Path $dest -PathType Container)) {
    Write-Host "githubpage folder not found: $dest" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path $html)) {
    Write-Host "CV not found: $html" -ForegroundColor Red
    exit 1
}

Copy-Item -LiteralPath $html -Destination (Join-Path $dest 'index.html') -Force

# assets\ mirrored: a file removed from cv\assets is removed from githubpage\assets too.
robocopy (Join-Path $src 'assets') (Join-Path $dest 'assets') /MIR /NJH /NJS /NFL /NDL /NP | Out-Null
if ($LASTEXITCODE -ge 8) {
    Write-Host "FAILED  copying assets (robocopy exit $LASTEXITCODE)" -ForegroundColor Red
    exit 1
}

Write-Host "COPIED  -> $dest (index.html, assets\)" -ForegroundColor Green
exit 0

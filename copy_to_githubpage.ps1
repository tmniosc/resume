# Copy the English CV into the GitHub Pages clone (githubpage\ = github.com/tmniosc/resume), then commit and push it.
#   cv_..._automationengineer.html -> githubpage\index.html
#   assets\ (fonts, photo)         -> githubpage\assets\
# The repo's GitHub Actions workflow publishes the page on every push to main.
# Runs by itself at the end of export_pdf.ps1.
#
#   .\copy_to_githubpage.ps1            -> copy, commit, push
#   .\copy_to_githubpage.ps1 -NoPush    -> copy only

param([switch]$NoPush)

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

if ($NoPush) { exit 0 }

# Commit and push only when something changed.
git -C $dest add -A
git -C $dest diff --cached --quiet
if ($LASTEXITCODE -eq 0) {
    Write-Host "PUSH    nothing changed, not pushed" -ForegroundColor Yellow
    exit 0
}
git -C $dest commit -q -m "Update CV $(Get-Date -Format 'yyyy-MM-dd HH:mm')"

# Take in commits made on GitHub (e.g. a workflow edit) before pushing.
git -C $dest pull --rebase -q origin main
if ($LASTEXITCODE -ne 0) {
    Write-Host "FAILED  git pull --rebase in $dest - fix it there, then push" -ForegroundColor Red
    exit 1
}
git -C $dest push -q origin main
if ($LASTEXITCODE -ne 0) {
    Write-Host "FAILED  git push in $dest" -ForegroundColor Red
    exit 1
}
Write-Host "PUSHED  -> github.com/tmniosc/resume (the page updates in a minute or two)" -ForegroundColor Green
exit 0

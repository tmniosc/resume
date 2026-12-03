# Export the CV (or every .html in this folder) to PDF with Chrome or Edge in headless mode.
# The PDF gets the same name as the HTML, next to it. Page size and margins come from the CV's @page rule (A4).
# The English CV is first copied to index.html (the GitHub Pages page); index.html itself gets no PDF.
# At the end the CV files are committed and pushed to github.com/tmniosc/resume; its workflow publishes the page.
#
#   .\export_pdf.ps1                       -> every .html in this folder, then commit + push
#   .\export_pdf.ps1 .\cv_xxx.html          -> one file, then commit + push
#   .\export_pdf.ps1 -NoPush               -> export only, no commit / push
#
# Or double-click export_pdf.bat.

param(
    [string]$Path = $PSScriptRoot,
    [switch]$NoPush
)

$root    = $PSScriptRoot
$enCv    = Join-Path $root 'cv_tranminhnhat_0366217737_automationengineer.html'
$index   = Join-Path $root 'index.html'

# GitHub Pages serves index.html: keep it identical to the English CV.
if (Test-Path $enCv) {
    Copy-Item -LiteralPath $enCv -Destination $index -Force
    Write-Host "COPIED  $(Split-Path $enCv -Leaf) -> index.html" -ForegroundColor Green
} else {
    Write-Host "English CV not found: $enCv (index.html not updated)" -ForegroundColor Yellow
}

$candidates = @(
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
    "$env:LocalAppData\Google\Chrome\Application\chrome.exe",
    "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
    "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe"
)
$browser = $candidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $browser) {
    Write-Host "Chrome or Edge was not found." -ForegroundColor Red
    exit 1
}

if (Test-Path $Path -PathType Leaf) {
    $files = @(Get-Item $Path)
} else {
    $files = @(Get-ChildItem -Path $Path -Filter *.html -File | Where-Object { $_.Name -ne 'index.html' })
}
if ($files.Count -eq 0) {
    Write-Host "No .html file found in $Path" -ForegroundColor Yellow
    exit 1
}

# A separate browser profile, so an open Chrome / Edge window does not interfere.
$profileDir = Join-Path $env:TEMP 'cv_pdf_export_profile'

foreach ($file in $files) {
    $pdf = [IO.Path]::ChangeExtension($file.FullName, '.pdf')
    if (Test-Path $pdf) { Remove-Item -LiteralPath $pdf -Force }
    $url = ([Uri]$file.FullName).AbsoluteUri

    & $browser --headless=new --disable-gpu --no-pdf-header-footer `
        "--user-data-dir=$profileDir" --virtual-time-budget=5000 `
        "--print-to-pdf=$pdf" $url 2>$null | Out-Null

    if (Test-Path $pdf) {
        $kb = [math]::Round((Get-Item $pdf).Length / 1KB)
        Write-Host "OK      $pdf  ($kb KB)" -ForegroundColor Green
    } else {
        Write-Host "FAILED  $($file.Name)" -ForegroundColor Red
    }
}

if ($NoPush) { exit 0 }

# Commit and push the CV files (only these, so unrelated work in progress stays local).
git -C $root add -A -- index.html assets '*.html' '*.pdf'
# Git for Windows diffs *.pdf as text (diff=astextplain), so a PDF re-exported with the same
# content counts as unchanged here: no commit just because the PDF bytes (timestamps) differ.
git -C $root diff --cached --quiet
if ($LASTEXITCODE -eq 0) {
    git -C $root reset -q
    Write-Host "PUSH    nothing changed, not pushed" -ForegroundColor Yellow
    exit 0
}
git -C $root commit -q -m "Update CV $(Get-Date -Format 'yyyy-MM-dd HH:mm')"

# Take in commits made on GitHub (e.g. a workflow edit) before pushing.
git -C $root pull --rebase --autostash -q origin main
if ($LASTEXITCODE -ne 0) {
    Write-Host "FAILED  git pull --rebase - fix it in $root, then git push" -ForegroundColor Red
    exit 1
}
git -C $root push -q origin main
if ($LASTEXITCODE -ne 0) {
    Write-Host "FAILED  git push" -ForegroundColor Red
    exit 1
}
Write-Host "PUSHED  -> github.com/tmniosc/resume (the page updates in a minute or two)" -ForegroundColor Green
exit 0

# Export the CV (or every .html in this folder) to PDF with Chrome or Edge in headless mode.
# The PDF gets the same name as the HTML, next to it. Page size and margins come from the CV's @page rule (A4).
# Then copy_to_githubpage.ps1 copies the English CV + assets into githubpage\.
#
#   .\export_pdf.ps1                       -> every .html in this folder
#   .\export_pdf.ps1 .\cv_xxx.html          -> one file
#
# Or double-click export_pdf.bat.

param([string]$Path = $PSScriptRoot)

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
    $files = @(Get-ChildItem -Path $Path -Filter *.html -File)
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

# Keep the GitHub Pages copy (githubpage\index.html + assets\) in step with the CV.
& (Join-Path $PSScriptRoot 'copy_to_githubpage.ps1')

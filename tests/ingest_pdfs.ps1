Write-Host "========================================" -ForegroundColor Cyan
Write-Host "PDF Ingestion Script" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

try {
    $pythonVersion = python --version 2>&1
    Write-Host "Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Python not found. Please install Python first." -ForegroundColor Red
    exit 1
}

$pdfDir = "data\pdfs"
if (-not (Test-Path $pdfDir)) {
    Write-Host "Creating PDF directory: $pdfDir" -ForegroundColor Yellow
    New-Item -ItemType Directory -Path $pdfDir -Force | Out-Null
}

$pdfFiles = Get-ChildItem -Path $pdfDir -Filter "*.pdf" -ErrorAction SilentlyContinue
$pdfCount = ($pdfFiles | Measure-Object).Count

Write-Host "PDF files found: $pdfCount" -ForegroundColor $(if ($pdfCount -gt 0) { "Green" } else { "Yellow" })

if ($pdfCount -eq 0) {
    Write-Host ""
    Write-Host "WARNING: No PDF files found in $pdfDir" -ForegroundColor Yellow
    Write-Host "Please add PDF files to $pdfDir before running ingestion." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Example PDF filenames:" -ForegroundColor Cyan
    Write-Host "  - Apple_2023_10K.pdf" -ForegroundColor Gray
    Write-Host "  - Microsoft_2023_10K.pdf" -ForegroundColor Gray
    Write-Host "  - Tesla_2023_10K.pdf" -ForegroundColor Gray
    Write-Host ""
    exit 0
}

Write-Host ""
Write-Host "Starting ingestion..." -ForegroundColor Yellow
Write-Host ""

python -m src.ingest

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "Ingestion completed successfully!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "You can now query PDFs using the API." -ForegroundColor Cyan
} else {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "Ingestion failed!" -ForegroundColor Red
    Write-Host "========================================" -ForegroundColor Red
    Write-Host ""
    Write-Host "Check the error messages above." -ForegroundColor Yellow
    exit 1
}

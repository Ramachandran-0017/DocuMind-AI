$ErrorActionPreference="Stop"
$target=Join-Path $PSScriptRoot "../.runtime/tessdata"
New-Item -ItemType Directory -Force $target | Out-Null
$file=Join-Path $target "eng.traineddata"
if (!(Test-Path $file)) {
 Invoke-WebRequest https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata -OutFile $file
}
if ((Get-FileHash $file).Hash -ne "7D4322BD2A7749724879683FC3912CB542F19906C83BCC1A52132556427170B2") { throw "Unexpected Tesseract data. Verify upstream." }
$env:TESSDATA_PREFIX=(Resolve-Path $target).Path

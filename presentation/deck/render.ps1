# Export each slide to PNG (for checking) and the deck to PDF, using PowerPoint.
param([string]$Deck, [string]$OutDir)
$ppt = New-Object -ComObject PowerPoint.Application
try {
    $pres = $ppt.Presentations.Open($Deck, $true, $false, $false)
    New-Item -ItemType Directory -Force $OutDir | Out-Null
    $i = 1
    foreach ($slide in $pres.Slides) {
        $slide.Export((Join-Path $OutDir ("slide-{0:D2}.png" -f $i)), "PNG", 1600, 900)
        $i++
    }
    $pres.SaveAs(($Deck -replace '\.pptx$', '.pdf'), 32)
    $pres.Close()
} finally {
    $ppt.Quit()
}

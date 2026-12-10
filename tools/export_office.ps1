$ErrorActionPreference = 'Stop'
$out = Join-Path (Split-Path $PSScriptRoot -Parent) 'deliverables'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$records = @()
try {
    foreach ($file in Get-ChildItem -LiteralPath $out -Filter '*.docx') {
        $doc = $word.Documents.Open($file.FullName, $false, $false)
        try {
            $doc.Repaginate()
            foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
            $null = $doc.Fields.Update()
            $doc.Repaginate()
            $doc.Save()
            $pdf = [System.IO.Path]::ChangeExtension($file.FullName, '.pdf')
            $doc.ExportAsFixedFormat($pdf, 17)
            $records += @{file=$file.Name; pages=$doc.ComputeStatistics(2); pdf=[System.IO.Path]::GetFileName($pdf)}
        } finally { $doc.Close(0) }
    }
} finally {
    if ($word.Documents.Count -eq 0) { $word.Quit() }
    $null = [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word)
}
$powerpoint = New-Object -ComObject PowerPoint.Application
try {
    $file = Get-ChildItem -LiteralPath $out -Filter '*.pptx' | Select-Object -First 1
    $deck = $powerpoint.Presentations.Open($file.FullName, $true, $false, $false)
    try {
        $deck.SaveAs([System.IO.Path]::ChangeExtension($file.FullName,'.pdf'),32)
        $render = Join-Path $out '_render\slides'
        $null = New-Item -ItemType Directory -Force -Path $render
        for ($i=1; $i -le $deck.Slides.Count; $i++) {
            $deck.Slides.Item($i).Export((Join-Path $render ('slide{0:d2}.png' -f $i)), 'PNG',1600,900)
        }
        $records += @{file=$file.Name; slides=$deck.Slides.Count; pdf=[System.IO.Path]::GetFileName([System.IO.Path]::ChangeExtension($file.FullName,'.pdf'))}
    } finally { $deck.Close() }
} finally {
    if ($powerpoint.Presentations.Count -eq 0) { $powerpoint.Quit() }
    $null = [System.Runtime.InteropServices.Marshal]::ReleaseComObject($powerpoint)
}
$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false
$excel.DisplayAlerts = $false
try {
    $file = Get-ChildItem -LiteralPath $out -Filter '*.xlsx' | Select-Object -First 1
    $book = $excel.Workbooks.Open($file.FullName, 0, $true)
    try {
        $records += @{file=$file.Name; excel_open='PASS'; sheets=$book.Worksheets.Count; rows=$book.Worksheets.Item(1).UsedRange.Rows.Count}
    } finally { $book.Close($false) }
} finally {
    if ($excel.Workbooks.Count -eq 0) { $excel.Quit() }
    $null = [System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
}
$records | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $out 'evidence\office.json') -Encoding UTF8
$records | ConvertTo-Json -Depth 4 | Write-Output

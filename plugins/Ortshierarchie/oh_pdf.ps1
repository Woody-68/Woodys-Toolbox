# Text und Seitenbilder aus einer PDF, mit dem PDF-Leser und der Texterkennung von Windows 10/11.
# Wird vom Plugin Ortshierarchie unsichtbar gestartet und liest Auftraege von der Standardeingabe (UTF-8, je Zeile
# einer, Felder mit Tabulator getrennt). Jede Antwort ist eine Zeile: "OK<Tab>..." oder "FEHLER<Tab>Text".
#   open <Pfad>                      -> OK <Seitenzahl> <Sprache der Texterkennung oder leer>
#   text <Nr>                        -> OK <erkannter Text, UTF-8 als Base64>
#   page <Nr> <lange Seite> <Ziel>   -> OK    (schreibt ein JPEG)
# Die PDF wird nur gelesen, nichts geht ins Internet.
# (Nur ASCII-Zeichen in dieser Datei: PowerShell 5 liest sie sonst falsch.)
$ErrorActionPreference = 'Stop'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$reader = New-Object System.IO.StreamReader([Console]::OpenStandardInput(), $utf8)
$writer = New-Object System.IO.StreamWriter([Console]::OpenStandardOutput(), $utf8)
$writer.AutoFlush = $true
$jpeg = [Guid]'1a34f5c1-4a5a-46dc-b644-1f4567e7a676'

function Send-Answer([string[]]$parts) { $writer.Write(($parts -join "`t").Replace("`r", ' ').Replace("`n", ' ') + "`n") }

try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    [void][Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
    [void][Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
    [void][Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
    [void][Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
    [void][Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
    [void][Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
    [void][Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]
    $methods = [System.WindowsRuntimeSystemExtensions].GetMethods() |
        Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 }
    $withResult = ($methods | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
    $noResult = ($methods | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage((New-Object Windows.Globalization.Language 'de-DE'))
    if ($null -eq $engine) { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }
} catch {
    Send-Answer 'FEHLER', $_.Exception.Message
    exit 1
}

function Wait-Result($operation, [Type]$type) {
    $task = $withResult.MakeGenericMethod($type).Invoke($null, @($operation))
    $task.GetAwaiter().GetResult()
}

function Wait-Action($action) {
    $task = $noResult.Invoke($null, @($action))
    [void]$task.GetAwaiter().GetResult()
}

function Write-Page($page, $stream, [double]$long) {
    $factor = $long / [Math]::Max($page.Size.Width, $page.Size.Height)
    $options = New-Object Windows.Data.Pdf.PdfPageRenderOptions
    $options.DestinationWidth = [uint32][Math]::Max(1, [Math]::Round($page.Size.Width * $factor))
    $options.DestinationHeight = [uint32][Math]::Max(1, [Math]::Round($page.Size.Height * $factor))
    $options.BitmapEncoderId = $jpeg
    Wait-Action ($page.RenderToStreamAsync($stream, $options))
}

$pdf = $null
while ($null -ne ($line = $reader.ReadLine())) {
    $job = $line.Split("`t")
    try {
        if ($job[0] -eq 'open') {
            $file = Wait-Result ([Windows.Storage.StorageFile]::GetFileFromPathAsync($job[1])) ([Windows.Storage.StorageFile])
            $pdf = Wait-Result ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
            $language = ''
            if ($null -ne $engine) { $language = $engine.RecognizerLanguage.LanguageTag }
            Send-Answer 'OK', $pdf.PageCount, $language
        }
        elseif ($job[0] -eq 'text' -or $job[0] -eq 'page') {
            $page = $pdf.GetPage([uint32]([int]$job[1] - 1))
            $stream = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
            try {
                if ($job[0] -eq 'page') {
                    Write-Page $page $stream ([double]$job[2])
                    $source = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream.GetInputStreamAt(0))
                    $target = [System.IO.File]::Create($job[3])
                    try { $source.CopyTo($target) } finally { $target.Dispose(); $source.Dispose() }
                    Send-Answer 'OK', ''
                } else {
                    if ($null -eq $engine) { throw 'In Windows ist keine Texterkennung eingerichtet.' }
                    Write-Page $page $stream ([Math]::Min(3000, [Windows.Media.Ocr.OcrEngine]::MaxImageDimension))
                    $decoder = Wait-Result ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
                    $bitmap = Wait-Result ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
                    try {
                        $result = Wait-Result ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
                        $text = ($result.Lines | ForEach-Object { $_.Text }) -join "`n"
                    } finally { $bitmap.Dispose() }
                    Send-Answer 'OK', ([Convert]::ToBase64String($utf8.GetBytes($text)))
                }
            } finally { $stream.Dispose(); $page.Dispose() }
        }
        else { Send-Answer 'FEHLER', 'unbekannter Auftrag' }
    } catch {
        $err = $_.Exception
        while ($err.InnerException) { $err = $err.InnerException }
        Send-Answer 'FEHLER', $err.Message
    }
}

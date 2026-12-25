# Seitenbilder aus einer PDF mit dem PDF-Leser von Windows 10/11 (Windows.Data.Pdf).
# Wird vom Kirchenbuch Assistent unsichtbar gestartet und liest Auftraege von der Standardeingabe (UTF-8, je Zeile
# einer, Felder mit Tabulator getrennt). Jede Antwort ist eine Zeile: "OK<Tab>..." oder "FEHLER<Tab>Text".
#   open <Pfad>                      -> OK <Seitenzahl>
#   page <Nr> <lange Seite> <Ziel>   -> OK <Breite> <Hoehe>     (schreibt ein JPEG)
#   quit
# Die PDF wird nur gelesen. (Nur ASCII-Zeichen in dieser Datei: PowerShell 5 liest sie sonst falsch.)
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
    $methods = [System.WindowsRuntimeSystemExtensions].GetMethods() |
        Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 }
    $withResult = ($methods | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
    $noResult = ($methods | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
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

$pdf = $null
while ($null -ne ($line = $reader.ReadLine())) {
    $job = $line.Split("`t")
    try {
        if ($job[0] -eq 'quit') { break }
        elseif ($job[0] -eq 'open') {
            $file = Wait-Result ([Windows.Storage.StorageFile]::GetFileFromPathAsync($job[1])) ([Windows.Storage.StorageFile])
            $pdf = Wait-Result ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
            Send-Answer 'OK', $pdf.PageCount
        }
        elseif ($job[0] -eq 'page') {
            $page = $pdf.GetPage([uint32]([int]$job[1] - 1))
            $stream = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
            try {
                $factor = [double]$job[2] / [Math]::Max($page.Size.Width, $page.Size.Height)
                $options = New-Object Windows.Data.Pdf.PdfPageRenderOptions
                $options.DestinationWidth = [uint32][Math]::Max(1, [Math]::Round($page.Size.Width * $factor))
                $options.DestinationHeight = [uint32][Math]::Max(1, [Math]::Round($page.Size.Height * $factor))
                $options.BitmapEncoderId = $jpeg
                Wait-Action ($page.RenderToStreamAsync($stream, $options))
                $source = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream.GetInputStreamAt(0))
                $target = [System.IO.File]::Create($job[3] + '.teil')
                try { $source.CopyTo($target) } finally { $target.Dispose(); $source.Dispose() }
                if ([System.IO.File]::Exists($job[3])) { [System.IO.File]::Delete($job[3]) }
                [System.IO.File]::Move($job[3] + '.teil', $job[3])
                Send-Answer 'OK', $options.DestinationWidth, $options.DestinationHeight
            } finally { $stream.Dispose(); $page.Dispose() }
        }
        else { Send-Answer 'FEHLER', 'unbekannter Auftrag' }
    } catch {
        $err = $_.Exception
        while ($err.InnerException) { $err = $err.InnerException }
        Send-Answer 'FEHLER', $err.Message
    }
}

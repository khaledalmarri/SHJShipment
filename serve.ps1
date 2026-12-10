# Tiny local web server for the dashboard (optional: you can also just double-click index.html)
param([int]$Port = 5173)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$l = New-Object Net.HttpListener
$l.Prefixes.Add("http://localhost:$Port/")
$l.Start()
"Serving $root on http://localhost:$Port/"
while ($l.IsListening) {
  $c = $l.GetContext()
  try {
    $p = [Uri]::UnescapeDataString($c.Request.Url.AbsolutePath.TrimStart('/'))
    if (-not $p) { $p = 'index.html' }
    $f = Join-Path $root $p
    if ((Test-Path $f -PathType Leaf) -and ((Resolve-Path $f).Path.StartsWith($root))) {
      $b = [IO.File]::ReadAllBytes($f)
      $c.Response.ContentType = switch ([IO.Path]::GetExtension($f)) { '.html' { 'text/html; charset=utf-8' } '.js' { 'text/javascript' } '.css' { 'text/css' } default { 'application/octet-stream' } }
      $c.Response.Headers.Add('Cache-Control', 'no-store')
      $c.Response.OutputStream.Write($b, 0, $b.Length)
    } else { $c.Response.StatusCode = 404 }
  } catch { } finally { $c.Response.Close() }
}

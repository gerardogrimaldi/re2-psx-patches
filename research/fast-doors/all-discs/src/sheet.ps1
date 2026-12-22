param([string]$Out,[int]$Cols,[string]$List)
Add-Type -AssemblyName System.Drawing
$f=Get-Content -Encoding UTF8 $List; $w=560; $h=338; $rows=[math]::Ceiling($f.Count/$Cols)
$b=New-Object System.Drawing.Bitmap ($w*$Cols),($h*$rows); $g=[System.Drawing.Graphics]::FromImage($b); $i=0
foreach($p in $f){ $m=[System.Drawing.Image]::FromFile($p); $g.DrawImage($m,($i%$Cols)*$w,[math]::Floor($i/$Cols)*$h,$w-4,$h-4); $m.Dispose(); $i++ }
$b.Save($Out,[System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $b.Dispose()

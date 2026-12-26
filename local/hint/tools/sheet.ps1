param([string]$out, [string[]]$names)
Add-Type -AssemblyName System.Drawing
$cols=3; $w=393; $h=237; $rows=[math]::Ceiling($names.Count/$cols)
$bmp=New-Object System.Drawing.Bitmap ($cols*$w), ($rows*$h)
$g=[System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::Black)
$font=New-Object System.Drawing.Font 'Arial',18,([System.Drawing.FontStyle]::Bold)
for($i=0;$i -lt $names.Count;$i++){
  $x=($i%$cols)*$w; $y=[math]::Floor($i/$cols)*$h
  $img=[System.Drawing.Image]::FromFile((Join-Path $PSScriptRoot ($names[$i]+'.png')))
  $g.DrawImage($img,$x,$y,$w,$h); $img.Dispose()
  $g.DrawString($names[$i],$font,[System.Drawing.Brushes]::Yellow,($x+8),($y+4))
}
$bmp.Save((Join-Path $PSScriptRoot $out),[System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()

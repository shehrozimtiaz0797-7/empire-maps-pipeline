# Empire Maps LIVE: plays the quiz clips to YouTube for 11 h 45 min (under 12 h, so YouTube saves the recording and the hours count).
# Everything stays in the folder EmpireLive of this user. The stream key is asked once and saved encrypted for this Windows user only.
param([double]$Hours = 11.75, [string]$Server = 'rtmps://a.rtmps.youtube.com/live2', [string]$Folder = '')
$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'
if (-not $Folder) { $Folder = Join-Path $HOME 'EmpireLive' }
$win = $env:OS -eq 'Windows_NT'; $curl = if ($win) { 'curl.exe' } else { 'curl' }
New-Item -ItemType Directory -Force $Folder, (Join-Path $Folder 'paper') | Out-Null; Set-Location $Folder
function Get-File($url, $out) {
  if (Test-Path $out) { return }
  for ($k = 1; $k -le 8; $k++) {
    & $curl -L --fail --retry 5 -C - -# -o "$out.part" $url
    if ($LASTEXITCODE -eq 0) { Move-Item -Force "$out.part" $out; return }
    Write-Host "  Internet ruk gaya, dobara koshish ($k)..."; Start-Sleep 5
  }
  throw "Download nahi hua: $url"
}
Write-Host ''; Write-Host '  EMPIRE MAPS LIVE' -ForegroundColor Yellow; Write-Host ''
# 1. ffmpeg (free program that sends the video)
$ff = if ($win) { Join-Path $Folder 'ffmpeg.exe' } else { 'ffmpeg' }
if ($win -and -not (Test-Path $ff)) {
  Write-Host '  1/3 Video program download ho raha hai (sirf pehli dafa)...'
  Get-File 'https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip' 'ffmpeg.zip'
  Expand-Archive -Force 'ffmpeg.zip' 'fftmp'; Get-ChildItem 'fftmp' -Recurse -Filter 'ffmpeg.exe' | Select-Object -First 1 | Move-Item -Force -Destination $ff
  Remove-Item -Recurse -Force 'fftmp', 'ffmpeg.zip'
}
# 2. clips
$base = 'https://github.com/shehrozimtiaz0797-7/empire-maps-pipeline/releases/download'; $clips = @()
foreach ($v in @(@('live-v2', 'paper'), @('live-v1', 'clips'))) {   # live-v2: paper style, chosen by the owner on 27 Dec 2026. live-v1: the first style, only while the new clips are not ready
  $tag, $dir = $v; $list0 = "packs-$dir.txt"; New-Item -ItemType Directory -Force $dir | Out-Null; $new = 0
  & $curl -L --fail --retry 5 -s -o 'packs.new' "$base/$tag/packs.txt"
  if ($LASTEXITCODE -eq 0) { Move-Item -Force 'packs.new' $list0 }
  if (Test-Path $list0) {
    foreach ($p in (Get-Content $list0 | Where-Object { $_.Trim() })) {
      $p = $p.Trim(); $done = "$dir/$p.done"
      if (-not (Test-Path $done) -and $new -lt 3) {      # 3 new packs (about 1 GB) a day, so the live never waits long for the download
        Write-Host "  2/3 Live ki videos download ho rahi hain: $p"; Get-File "$base/$tag/$p" $p; Expand-Archive -Force $p $dir; Remove-Item -Force $p; Set-Content $done 'ok'; $new++ }
    }
  }
  $clips = @(Get-ChildItem $dir -Filter '*.ts' | ForEach-Object { $_.Name } | Where-Object { $_ -notmatch '^[pq]125\.ts$' } | ForEach-Object { "$dir/$_" })   # 125: border file is wrong for that year
  if ($clips.Count -ge 10) { break }
}
if ($clips.Count -lt 10) { throw 'Videos nahi milin.' }
# 3. stream key: typed here only, never shown
$kf = 'key.txt'
if (-not (Test-Path $kf)) {
  Write-Host ''; Write-Host '  3/3 YouTube Studio > Create > Go live > Stream > "Stream key" copy karein,' -ForegroundColor Cyan
  Write-Host '      phir yahan right-click se paste karein aur Enter dabayein. (Key nazar nahi aayegi. Kisi ko na dein.)' -ForegroundColor Cyan
  $sec = Read-Host '  Stream key' -AsSecureString; ConvertFrom-SecureString $sec | Set-Content $kf
}
$sec = Get-Content $kf | ConvertTo-SecureString; $key = (New-Object System.Net.NetworkCredential('', $sec)).Password.Trim()
if ($key.Length -lt 10) { Remove-Item $kf; throw 'Key sahi nahi lagi. Dobara chalayein aur key paste karein.' }
# keep the computer awake while the live runs (the screen may switch off)
if ($win) { try { Add-Type -Name P -Namespace W -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'; [W.P]::SetThreadExecutionState([uint32]2147483649) | Out-Null } catch {} }
$len = 51.2; $fast = 0
# Only one sender at a time: two programs with the same key throw each other out. The newest window wins, older ones stop by themselves.
"$PID" | Set-Content 'pid.txt'
if ($win) { Get-Process ffmpeg -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $ff } | Stop-Process -Force -ErrorAction SilentlyContinue; Start-Sleep 2 }
function Test-Mine { (Get-Content 'pid.txt' -ErrorAction SilentlyContinue | Select-Object -First 1) -eq "$PID" }
$tries = 0; $worked = $false
# A restart in the middle keeps the first end time, so the whole live stays under 12 hours (a longer one may not be saved)
$sf = 'session.txt'; $end = $null; $now = Get-Date
if (Test-Path $sf) { try { $end = [datetime]::ParseExact((Get-Content $sf -Raw).Trim(), 's', [Globalization.CultureInfo]::InvariantCulture) } catch { $end = $null } }
elseif ((Get-Item $kf).LastWriteTime -gt $now.AddHours(-11)) { $end = (Get-Item $kf).LastWriteTime.AddHours($Hours) }
if ($null -eq $end -or $end -lt $now.AddMinutes(3) -or $end -gt $now.AddHours($Hours)) { $end = $now.AddHours($Hours) }
$end.ToString('s') | Set-Content $sf
Write-Host ''; Write-Host ("  LIVE CHAL RAHA HAI. Khud band hoga: {0:hh:mm tt}. Is window ko band na karein." -f $end) -ForegroundColor Green
Write-Host '  Pehle band karna ho to: Ctrl + C'; Write-Host ''
$last = @()
while ((Get-Date) -lt $end.AddSeconds(-20)) {
  if (-not (Test-Mine)) { Write-Host '  Live ab doosri window se chal rahi hai. Ye window band kar dein.' -ForegroundColor Yellow; exit 0 }
  $left = ($end - (Get-Date)).TotalSeconds; $need = [math]::Max(1, [math]::Floor($left / $len)); $list = New-Object System.Collections.Generic.List[string]
  while ($list.Count -lt $need) {                       # every question once, in a new order, then again in another order
    $r = @($clips | Sort-Object { Get-Random }); $first = @($r | Where-Object { $last -notcontains $_ }); $r = $first + @($r | Where-Object { $last -contains $_ })
    foreach ($c in $r) { if ($list.Count -lt $need) { $list.Add($c) } }
    $last = @($r | Select-Object -Last ([math]::Min(40, [int]($clips.Count / 3))))
  }
  $txt = "ffconcat version 1.0`n" + (($list | ForEach-Object { "file '$_'`nduration $len" }) -join "`n") + "`n"
  [IO.File]::WriteAllText((Join-Path $Folder 'list.txt'), $txt)
  $t = Get-Date
  # 27 Dec: sent as a steady 0.4 Mbit/s in 720p, 10 seconds ahead, and catches up after a stall. The clips themselves need up to 3 Mbit/s for moments: too much for the owner's upload, the sound broke up.
  $ErrorActionPreference = 'Continue'   # Windows PowerShell stops the script when a program writes a warning otherwise
  & $ff -hide_banner -loglevel error -readrate 1 -readrate_catchup 2 -readrate_initial_burst 10 -f concat -safe 0 -i list.txt -vf 'scale=1280:720:flags=bicubic,fps=15' -c:v libx264 -preset veryfast -b:v 330k -minrate 330k -maxrate 330k -bufsize 990k -x264-params 'nal-hrd=cbr:force-cfr=1' -g 30 -keyint_min 30 -sc_threshold 0 -pix_fmt yuv420p -c:a aac -b:a 64k -ar 48000 -flvflags no_duration_filesize -f flv "$Server/$key" 2>&1 | ForEach-Object { ([string]$_).Replace($key, '***') | Add-Content 'log.txt' }
  $ErrorActionPreference = 'Stop'
  if ((Get-Date) -lt $end.AddSeconds(-20)) {
    if (((Get-Date) - $t).TotalSeconds -lt 30) { $fast++ } else { $fast = 0; $worked = $true }
    if ($fast -ge 6 -and $worked) { Start-Sleep 45 }      # the internet is away for longer: keep trying all night
    elseif ($fast -ge 6) { Write-Host '  YouTube connect nahi ho raha. Key ghalat ho sakti hai ya Go live abhi on nahi hua (24 ghante lagte hain).' -ForegroundColor Red
      Write-Host '  Nayi key dene ke liye EmpireLive folder se key.txt delete karein aur dobara chalayein.' -ForegroundColor Red; exit 1 }
    $tries++; Write-Host ("  {0:hh:mm tt}  Internet ka connection toota ({1}), khud dobara jur raha hai..." -f (Get-Date), $tries) -ForegroundColor Yellow; Start-Sleep 4
  }
}
Write-Host '  Aaj ka live poora ho gaya. Shukriya!' -ForegroundColor Green

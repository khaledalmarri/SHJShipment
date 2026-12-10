# Builds the synthetic Project data for the "Smart Shipment Coordinator - SAER" team on Inception.
# All data is fictional. Hubs, road segments, traffic model, restriction windows, cargo rules, customers and
# carriers are the same ones the SAER dashboard (index.html) uses.
# Usage:  powershell -File build_data.ps1 -Date 2026-12-10
param([string]$Date = '2026-12-10', [string]$OutDir)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $OutDir) { $OutDir = Join-Path $Root 'project_files' }
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Inv = [cultureinfo]::InvariantCulture
$Day = [datetime]::ParseExact($Date, 'yyyy-MM-dd', $Inv)
$DayText = $Day.ToString('dddd d MMMM yyyy', $Inv)

$T0 = 480        # scenario time 08:00, minutes after midnight
$STEP = 30       # width of a departure window
$NWIN = 12       # windows 08:00 .. 13:30
$NOPT = 7        # departure options 08:00 .. 11:00
$LOAD = 8        # loading minutes at pickup
function Fmt([int]$m) { '{0:00}:{1:00}' -f [math]::Floor($m / 60), ($m % 60) }
function Stamp([int]$m) { "$Date $(Fmt $m)" }
function Num($v) { [string]::Format($Inv, '{0:0.0}', $v) }

# ---------------------------------------------------------------- reference data (from the dashboard)
$Hubs = @(
  @{id='PK';   en='Port Khalid';                 ar='ميناء خالد';                    type='port';       gate='yes'},
  @{id='HM';   en='Hamriyah Port and Free Zone'; ar='ميناء ومنطقة الحمرية الحرة';      type='port';       gate='yes'},
  @{id='SAIF'; en='SAIF Zone - Airport';         ar='المنطقة الحرة بمطار الشارقة';     type='free zone';  gate='yes'},
  @{id='IND';  en='Industrial Areas';            ar='المناطق الصناعية';               type='industrial'; gate='no'},
  @{id='CITY'; en='Sharjah City Centre';         ar='مركز مدينة الشارقة';             type='city';       gate='no'},
  @{id='MUW';  en='Muwaileh - University City';  ar='مويلح - المدينة الجامعية';        type='city';       gate='no'},
  @{id='SAJ';  en='Al Sajaa Industrial';         ar='الصجعة الصناعية';                type='industrial'; gate='no'},
  @{id='DHD';  en='Al Dhaid';                    ar='الذيد';                         type='town';       gate='no'},
  @{id='MLH';  en='Mleiha';                      ar='مليحة';                         type='town';       gate='no'},
  @{id='MDM';  en='Al Madam';                    ar='المدام';                        type='town';       gate='no'},
  @{id='KFK';  en='Khorfakkan Port';             ar='ميناء خورفكان';                  type='port';       gate='yes'},
  @{id='KLB';  en='Kalba';                       ar='كلباء';                         type='town';       gate='no'},
  @{id='DBA';  en='Dibba Al-Hisn';               ar='دبا الحصن';                      type='town';       gate='no'}
)
$HubIds = @($Hubs | ForEach-Object { $_.id })
$HubBy = @{}; foreach ($h in $Hubs) { $HubBy[$h.id] = $h }
function NewSeg($a, $b, $km, $min, $u, $ban) { @{a=$a; b=$b; km=$km; min=$min; u=$u; ban=$ban} }
$Edges = @(
  (NewSeg 'PK' 'CITY' 6.7 10 .95 1), (NewSeg 'PK' 'IND' 9.9 13 .9 1),   (NewSeg 'CITY' 'IND' 7.2 8 .95 1), (NewSeg 'PK' 'HM' 29.3 34 .75 0),
  (NewSeg 'HM' 'SAIF' 30.7 33 .6 0), (NewSeg 'IND' 'MUW' 9.7 12 .85 1), (NewSeg 'IND' 'SAIF' 17.3 19 .8 0), (NewSeg 'MUW' 'SAIF' 10.5 14 .7 0),
  (NewSeg 'SAIF' 'SAJ' 17.1 24 .5 0), (NewSeg 'HM' 'SAJ' 31.3 33 .45 0), (NewSeg 'SAJ' 'DHD' 34.2 28 .25 0), (NewSeg 'DHD' 'MLH' 21.3 19 .15 0),
  (NewSeg 'MLH' 'MDM' 24.9 26 .15 0), (NewSeg 'MUW' 'MLH' 51.3 38 .3 0), (NewSeg 'DHD' 'KFK' 66 52 .2 0),   (NewSeg 'DHD' 'DBA' 72.7 62 .15 0),
  (NewSeg 'KFK' 'DBA' 40.6 44 .25 0), (NewSeg 'KFK' 'KLB' 37.2 39 .3 0), (NewSeg 'MLH' 'KLB' 61.2 49 .15 0), (NewSeg 'MUW' 'MDM' 56.8 50 .3 0)
)
function SegId([int]$i) { 'SEG-{0:00}' -f ($i + 1) }
$BAN = @(@(390, 510), @(1050, 1200))     # 06:30-08:30 and 17:30-20:00 on restricted segments (illustrative rule)
$Inc = @{ id='INC-01'; edges=@(6); sev=.75; t0=460; t1=570 }   # accident on Industrial Areas - SAIF Zone, 07:40 to 09:30
$Customers = @(
  @('Al Noor Building Materials','النور لمواد البناء'), @('Gulf Fresh Foods','الخليج للأغذية الطازجة'), @('Sahara Steel Works','الصحراء لأعمال الحديد'),
  @('Blue Dune Electronics','الكثيب الأزرق للإلكترونيات'), @('Khor Marine Supplies','خور للتجهيزات البحرية'), @('Mleiha Dairy Farms','مزارع مليحة للألبان'),
  @('Falcon Petrochem','الصقر للبتروكيماويات'), @('Oasis Furniture','الواحة للأثاث'), @('Corniche Pharma','الكورنيش للأدوية'), @('Desert Rose Textiles','وردة الصحراء للمنسوجات')
)
function CusId([int]$n) { 'CUS-{0:00}' -f $n }
$Carriers = @('Sahm Logistics', 'Rimal Transport', 'Bahr Freight', 'Najm Cargo')
$Cargo = [ordered]@{
  general   = @{type='box truck';         max=12; haz='no';  en='general goods';                ar='بضائع عامة'}
  container = @{type='container trailer'; max=28; haz='no';  en='containers';                   ar='حاويات'}
  chilled   = @{type='reefer';            max=18; haz='no';  en='chilled food';                 ar='أغذية مبردة'}
  steel     = @{type='flatbed';           max=30; haz='no';  en='steel and building materials'; ar='حديد ومواد بناء'}
  chem      = @{type='tanker';            max=24; haz='yes'; en='chemicals (hazmat)';           ar='مواد كيميائية (خطرة)'}
}

# ---------------------------------------------------------------- traffic model (same formulas as the dashboard)
function BaseLoad([double]$m) {
  $h = ((($m % 1440) + 1440) % 1440) / 60
  $g = { param($c, $a, $s) $a * [math]::Exp( - [math]::Pow($h - $c, 2) / (2 * $s * $s)) }
  [math]::Min([double]1, [double].07 + (& $g 7.7 .85 1) + (& $g 13.5 .35 1.1) + (& $g 18.4 .95 1.4))
}
function EdgeTime([int]$i, [double]$m, [bool]$withInc) {
  $e = $Edges[$i]; $wait = 0
  if ($e.ban -eq 1) { $mm = $m % 1440; foreach ($w in $BAN) { if ($mm -ge $w[0] -and $mm -lt $w[1]) { $wait = $w[1] - $mm } } }
  $t = $m + $wait; $L = (BaseLoad $t) * (.3 + .7 * $e.u)
  if ($withInc -and ($Inc.edges -contains $i) -and $t -ge $Inc.t0 -and $t -lt $Inc.t1) { $L += $Inc.sev }
  $L = [math]::Max([double]0, [math]::Min([double]1.3, [double]$L))
  $wait + $e.min * 1.2 * (1 + .5 * $L + 1.9 * $L * $L)
}
function RouteTime($edgeIdx, [double]$m, [bool]$withInc) { $t = $m; foreach ($i in $edgeIdx) { $t += (EdgeTime $i $t $withInc) }; $t - $m }
function Get-Path($from, $to, $skip) {
  $dist = @{}; $prev = @{}; $done = @{}
  foreach ($h in $HubIds) { $dist[$h] = [double]::PositiveInfinity }
  $dist[$from] = 0
  while ($true) {
    $u = $null
    foreach ($h in $HubIds) { if (-not $done.ContainsKey($h) -and $dist[$h] -lt [double]::PositiveInfinity -and ($null -eq $u -or $dist[$h] -lt $dist[$u])) { $u = $h } }
    if ($null -eq $u -or $u -eq $to) { break }
    $done[$u] = 1
    for ($i = 0; $i -lt $Edges.Count; $i++) {
      if ($skip -contains $i) { continue }
      $e = $Edges[$i]
      if ($e.a -eq $u) { $v = $e.b } elseif ($e.b -eq $u) { $v = $e.a } else { continue }
      if ($done.ContainsKey($v)) { continue }
      $nd = $dist[$u] + $e.min
      if ($nd -lt $dist[$v]) { $dist[$v] = $nd; $prev[$v] = @{e=$i; u=$u} }
    }
  }
  if ($dist[$to] -eq [double]::PositiveInfinity) { return $null }
  $es = New-Object System.Collections.ArrayList; $hs = New-Object System.Collections.ArrayList
  $v = $to; [void]$hs.Add($to)
  while ($v -ne $from) { $p = $prev[$v]; $es.Insert(0, $p.e); $hs.Insert(0, $p.u); $v = $p.u }
  @{edges=@($es); hubs=@($hs); min=$dist[$to]}
}

# ---------------------------------------------------------------- routes and the travel-time lookup table
$script:RoutesByPair = @{}; $script:RouteList = New-Object System.Collections.ArrayList
function Add-Route($from, $to, $p, $letter) {
  $km = 0; foreach ($i in $p.edges) { $km += $Edges[$i].km }
  $times = @(); for ($w = 0; $w -lt $NWIN; $w++) { $times += [int][math]::Round((RouteTime $p.edges ($T0 + $w * $STEP) $true)) }
  $r = @{id="RTE-$from-$to-$letter"; from=$from; to=$to; edges=$p.edges; hubs=$p.hubs; km=$km; times=$times
         clear=[int][math]::Round((RouteTime $p.edges $T0 $false))}
  [void]$script:RouteList.Add($r); $r
}
function Ensure-Routes($from, $to) {
  $key = "$from>$to"
  if (-not $script:RoutesByPair.ContainsKey($key)) {
    $a = Get-Path $from $to @(); $list = @((Add-Route $from $to $a 'A')); $best = $null
    foreach ($i in $a.edges) {
      $p = Get-Path $from $to @($i)
      if ($p -and (($p.edges -join ',') -ne ($a.edges -join ',')) -and ($null -eq $best -or $p.min -lt $best.min)) { $best = $p }
    }
    if ($best) { $list += (Add-Route $from $to $best 'B') }
    $script:RoutesByPair[$key] = $list
  }
  $script:RoutesByPair[$key]
}
function WinIdx([int]$time) {
  $i = [math]::Floor(($time - $T0) / $STEP)
  if ($i -lt 0 -or $i -ge $NWIN) { throw "CHECK FAILED: time $(Fmt $time) is outside the route_times windows" }
  [int]$i
}
function BestTime($from, $to, [int]$time) {
  if ($from -eq $to) { return @{min=0; route=$null} }
  $w = WinIdx $time; $best = $null
  foreach ($r in (Ensure-Routes $from $to)) { if ($null -eq $best -or $r.times[$w] -lt $best.times[$w]) { $best = $r } }
  @{min=$best.times[$w]; route=$best}
}

# ---------------------------------------------------------------- scenario: trucks, requests, shipments in progress
function NewTrk($n, $type, $cap, $car, $hub, $status) { @{id=('TRK-{0:00}' -f $n); type=$type; cap=$cap; carrier=$Carriers[$car]; hub=$hub; status=$status} }
$Trucks = @(
  (NewTrk 1 'flatbed' 30 0 'IND' 'available'),           (NewTrk 2 'flatbed' 30 1 'SAJ' 'available'),  (NewTrk 3 'box truck' 12 2 'MUW' 'available'),
  (NewTrk 4 'box truck' 12 0 'SAJ' 'available'),         (NewTrk 5 'box truck' 12 3 'DHD' 'available'), (NewTrk 6 'tanker' 24 1 'HM' 'available'),
  (NewTrk 7 'tanker' 24 2 'IND' 'available'),            (NewTrk 8 'reefer' 18 0 'SAJ' 'on trip'),      (NewTrk 9 'reefer' 18 3 'MLH' 'on trip'),
  (NewTrk 10 'container trailer' 28 2 'KFK' 'available'), (NewTrk 11 'container trailer' 28 1 'PK' 'available'), (NewTrk 12 'box truck' 12 1 'IND' 'on trip'),
  (NewTrk 13 'flatbed' 30 3 'DHD' 'on trip'),            (NewTrk 14 'tanker' 24 0 'SAIF' 'on trip'),    (NewTrk 15 'container trailer' 28 2 'SAJ' 'on trip')
)
# permit / gate: status of the document on file. target: minutes of margin the deadline is built to leave.
function NewReq([int]$n, [int]$rcv, $chan, [int]$cus, $cargo, [int]$w, $from, $to, $permit, $gate, [int]$target) {
  @{id="REQ-$n"; rcv=$rcv; chan=$chan; cus=$cus; cargo=$cargo; w=$w; from=$from; to=$to; permit=$permit; gate=$gate; target=$target}
}
$Requests = @(
  (NewReq 101 425 'email'          1 'steel'     14 'IND'  'DHD' ''             ''             75),
  (NewReq 102 431 'WhatsApp'       4 'general'    6 'SAIF' 'KFK' ''             'confirmed'    90),
  (NewReq 103 438 'EDI'            7 'chem'      18 'HM'   'SAJ' 'valid'        'confirmed'    60),
  (NewReq 104 444 'phone call'     9 'chem'       9 'IND'  'MLH' 'not received' ''             120),
  (NewReq 105 452 'shipper portal' 2 'chilled'    9 'HM'   'KLB' ''             'confirmed'    120),
  (NewReq 106 461 'email'          8 'general'    5 'SAJ'  'MLH' ''             ''             -1),
  (NewReq 107 470 'shipper portal' 5 'container' 22 'KFK'  'HM'  ''             'confirmed'    80)
)
# slack: minutes between the incident-free arrival and the promised arrival (negative = promised too tightly).
function NewAct([int]$n, [int]$trk, [int]$cus, $cargo, [int]$w, $from, $to, $last, [int]$slack) { @{id="SHP-$n"; trk=('TRK-{0:00}' -f $trk); cus=$cus; cargo=$cargo; w=$w; from=$from; to=$to; last=$last; slack=$slack} }
$Active = @(
  (NewAct 2041 12 10 'general'    7 'CITY' 'SAJ' 'IND'  16),
  (NewAct 2042  8  6 'chilled'   11 'MLH'  'HM'  'SAJ'  14),
  (NewAct 2043 14  7 'chem'      16 'HM'   'IND' 'SAIF' 8),
  (NewAct 2044 13  3 'steel'     20 'SAJ'  'KFK' 'DHD' -18),
  (NewAct 2045  9  2 'chilled'    8 'KFK'  'MDM' 'MLH'  10),
  (NewAct 2046 15  5 'container' 24 'PK'   'KFK' 'SAJ'  16)
)

# ---------------------------------------------------------------- compliance, truck matching, slot planning
function Check-Request($r) {
  $c = $Cargo[$r.cargo]
  if ($r.w -gt $c.max) { return "weight $($r.w) t is above the $($c.max) t limit for $($c.en)" }
  if ($c.haz -eq 'yes' -and $r.permit -ne 'valid') { return 'hazmat permit not received' }
  if (($HubBy[$r.from].gate -eq 'yes' -or $HubBy[$r.to].gate -eq 'yes') -and $r.gate -ne 'confirmed') { return 'gate booking not confirmed' }
  ''
}
function Pick-Truck($r, $used) {
  $c = $Cargo[$r.cargo]; $best = $null; $bestDh = 0; $n = 0
  foreach ($t in $Trucks) {
    if ($t.status -ne 'available' -or $t.type -ne $c.type -or $t.cap -lt $r.w -or $used.ContainsKey($t.id)) { continue }
    $n++; $dh = (BestTime $t.hub $r.from $T0).min
    if ($null -eq $best -or $dh -lt $bestDh) { $best = $t; $bestDh = $dh }
  }
  @{truck=$best; candidates=$n; deadhead=$bestDh}
}
function Plan-Trip($r, $truck, [int]$deadline) {
  $opts = @()
  for ($k = 0; $k -lt $NOPT; $k++) {
    $dep = $T0 + $k * $STEP; $dh = (BestTime $truck.hub $r.from $dep).min
    $mdep = $dep + $dh + $LOAD; $main = BestTime $r.from $r.to $mdep; $arr = $mdep + $main.min
    $opts += @{dep=$dep; dh=$dh; mdep=$mdep; main=$main.min; route=$main.route; arr=$arr; total=$arr - $dep}
  }
  $elig = @($opts | Where-Object { $_.arr -le $deadline }); $missed = $false
  if ($elig.Count -eq 0) { $elig = $opts; $missed = $true }
  $min = ($elig | ForEach-Object { $_.total } | Measure-Object -Minimum).Minimum
  $pick = @($elig | Where-Object { $_.total -le $min + 4 })[0]
  @{pick=$pick; now=$opts[0]; missed=$missed}
}
function Run-Plan([bool]$setDeadlines) {
  $used = @{}; $out = @()
  foreach ($r in $Requests) {
    $res = @{req=$r; reason=(Check-Request $r); truck=$null; plan=$null}
    if ($setDeadlines -and $res.reason) { $r.deadline = [int]([math]::Ceiling(($T0 + (BestTime $r.from $r.to $T0).min + $r.target) / 10) * 10) }
    if (-not $res.reason) {
      $m = Pick-Truck $r $used
      if ($null -eq $m.truck) {
        $res.reason = "no available $($Cargo[$r.cargo].type)"
        if ($setDeadlines) { $r.deadline = [int]([math]::Ceiling(($T0 + (BestTime $r.from $r.to $T0).min + $r.target) / 10) * 10) }
      } else {
        $used[$m.truck.id] = 1; $res.truck = $m.truck; $res.candidates = $m.candidates
        if ($setDeadlines) {
          $first = Plan-Trip $r $m.truck 99999; $free = $first.pick
          if ($r.target -lt 0) { $r.deadline = [int]([math]::Ceiling(($first.now.arr + 12) / 5) * 5) }
          else { $r.deadline = [int]([math]::Ceiling(($free.arr + $r.target) / 10) * 10) }
        }
        $res.plan = Plan-Trip $r $m.truck $r.deadline
      }
    }
    $out += $res
  }
  $out
}
[void](Run-Plan $true)          # first pass fixes each request's deadline
$Plan = Run-Plan $false         # second pass is the expected result

# ---------------------------------------------------------------- delay sentinel
$Delays = @()
foreach ($s in $Active) {
  $rs = @(Ensure-Routes $s.last $s.to); $cur = $rs[0]; $s.route = $cur.id
  $s.promised = $T0 + $cur.clear + $s.slack
  $exp = $T0 + $cur.times[0]; $delay = $exp - $s.promised
  $onInc = @($cur.edges | Where-Object { $Inc.edges -contains $_ }).Count -gt 0
  $alt = $null; $save = 0
  if ($rs.Count -gt 1) { $save = $cur.times[0] - $rs[1].times[0]; if ($save -ge 4) { $alt = $rs[1] } }
  $Delays += @{s=$s; exp=$exp; delay=$delay; risk=($delay -gt 10); cause=$(if ($onInc) { 'incident INC-01' } else { 'congestion' }); alt=$alt; save=$save
               esc=(($delay -gt 10) -and ($delay -gt 45 -or $Cargo[$s.cargo].haz -eq 'yes'))}
}

# ---------------------------------------------------------------- request messages (free text, as they arrive)
function Msg($r) {
  $c = $Cargo[$r.cargo]; $cu = $Customers[$r.cus - 1]; $f = $HubBy[$r.from]; $t = $HubBy[$r.to]; $dl = Fmt $r.deadline
  switch ($r.id) {
    'REQ-101' { "Good morning. Please arrange transport for $($r.w) tonnes of $($c.en) from $($f.en) to $($t.en). It must be delivered by $dl today. Regards, $($cu[0])." }
    'REQ-102' { "السلام عليكم، نحتاج نقل $($r.w) طن $($c.ar) من $($f.ar) إلى $($t.ar)، والتسليم قبل الساعة $dl اليوم. $($cu[1])." }
    'REQ-103' { "ORDER|CUSTOMER=$(CusId $r.cus)|CLASS=$($r.cargo)|WEIGHT_T=$($r.w)|FROM=HUB-$($r.from)|TO=HUB-$($r.to)|DELIVER_BY=$dl" }
    'REQ-104' { "Call transcript. Caller from $($cu[0]): we have $($r.w) tonnes of chemicals, it is hazmat, to move from $($f.en) to $($t.en). It needs to be there by $dl." }
    'REQ-105' { "Cargo: $($c.en). Weight: $($r.w) t. Pickup: $($f.en). Delivery: $($t.en). Deliver by: $dl." }
    'REQ-106' { "Hello, we need $($r.w) tonnes of $($c.en) collected from $($f.en) and delivered to $($t.en) no later than $dl today. Thank you, $($cu[0])." }
    'REQ-107' { "Cargo: $($c.en). Weight: $($r.w) t. Pickup: $($f.en). Delivery: $($t.en). Deliver by: $dl." }
  }
}

# ---------------------------------------------------------------- write the Project files
$script:AllText = ''; $script:Counts = [ordered]@{}
function Save-Text($path, $text) { [IO.File]::WriteAllText($path, $text, (New-Object Text.UTF8Encoding($true))); $script:AllText += $text }
function Write-Csv($name, $cols, $rows) {
  $sb = New-Object Text.StringBuilder; [void]$sb.AppendLine(($cols -join ','))
  foreach ($r in $rows) {
    $vals = foreach ($c in $cols) { $v = [string]$r[$c]; if ($v -match '[,"\r\n]') { '"' + $v.Replace('"', '""') + '"' } else { $v } }
    [void]$sb.AppendLine(($vals -join ','))
  }
  Save-Text (Join-Path $OutDir $name) $sb.ToString(); $script:Counts[$name] = @($rows).Count
}
Get-ChildItem $OutDir -File | Remove-Item -Force

Write-Csv 'hubs.csv' @('hub_id','name_en','name_ar','hub_type','gate_booking_required') @($Hubs | ForEach-Object {
  @{hub_id="HUB-$($_.id)"; name_en=$_.en; name_ar=$_.ar; hub_type=$_.type; gate_booking_required=$_.gate} })
$segRows = @(); for ($i = 0; $i -lt $Edges.Count; $i++) { $e = $Edges[$i]
  $segRows += @{segment_id=(SegId $i); from_hub="HUB-$($e.a)"; to_hub="HUB-$($e.b)"; distance_km=(Num $e.km); free_flow_minutes=$e.min; truck_restricted=$(if ($e.ban -eq 1) { 'yes' } else { 'no' })} }
Write-Csv 'road_segments.csv' @('segment_id','from_hub','to_hub','distance_km','free_flow_minutes','truck_restricted') $segRows
Write-Csv 'restriction_windows.csv' @('restriction_id','applies_to','start_time','end_time','rule') @($BAN | ForEach-Object -Begin { $n = 0 } -Process { $n++
  @{restriction_id=('RST-{0:00}' -f $n); applies_to='segments with truck_restricted = yes'; start_time=(Fmt $_[0]); end_time=(Fmt $_[1]); rule='Trucks may not enter the segment. A truck that reaches it waits at the hub until end_time.'} })
Write-Csv 'incidents.csv' @('incident_id','incident_type','segment_ids','start_time','expected_end_time','description') @(
  @{incident_id=$Inc.id; incident_type='accident'; segment_ids=(($Inc.edges | ForEach-Object { SegId $_ }) -join ' '); start_time=(Stamp $Inc.t0); expected_end_time=(Stamp $Inc.t1)
    description='Accident between Industrial Areas and SAIF Zone - Airport. One lane closed in both directions.'})
Write-Csv 'customers.csv' @('customer_id','name_en','name_ar') @(1..$Customers.Count | ForEach-Object { @{customer_id=(CusId $_); name_en=$Customers[$_ - 1][0]; name_ar=$Customers[$_ - 1][1]} })
Write-Csv 'cargo_rules.csv' @('cargo_class','name_en','name_ar','required_truck_type','max_weight_t','hazmat','required_documents') @($Cargo.Keys | ForEach-Object { $c = $Cargo[$_]
  @{cargo_class=$_; name_en=$c.en; name_ar=$c.ar; required_truck_type=$c.type; max_weight_t=$c.max; hazmat=$c.haz; required_documents=$(if ($c.haz -eq 'yes') { 'hazmat_permit' } else { 'none' })} })
Write-Csv 'trucks.csv' @('truck_id','truck_type','capacity_t','carrier','current_hub','status') @($Trucks | ForEach-Object {
  @{truck_id=$_.id; truck_type=$_.type; capacity_t=$_.cap; carrier=$_.carrier; current_hub="HUB-$($_.hub)"; status=$_.status} })
Write-Csv 'shipment_requests.csv' @('request_id','received_at','channel','customer_id','message_text') @($Requests | ForEach-Object {
  @{request_id=$_.id; received_at=(Stamp $_.rcv); channel=$_.chan; customer_id=(CusId $_.cus); message_text=(Msg $_)} })
$docRows = @(); $dn = 0
foreach ($r in $Requests) {
  if ($r.permit) { $dn++; $docRows += @{document_id=('DOC-{0:00}' -f $dn); request_id=$r.id; document_type='hazmat_permit'; status=$r.permit} }
  if ($r.gate) { $dn++; $docRows += @{document_id=('DOC-{0:00}' -f $dn); request_id=$r.id; document_type='gate_booking'; status=$r.gate} }
}
Write-Csv 'documents.csv' @('document_id','request_id','document_type','status') $docRows
Write-Csv 'active_shipments.csv' @('shipment_id','customer_id','truck_id','cargo_class','weight_t','from_hub','to_hub','last_hub_passed','remaining_route_id','promised_arrival') @($Active | ForEach-Object {
  @{shipment_id=$_.id; customer_id=(CusId $_.cus); truck_id=$_.trk; cargo_class=$_.cargo; weight_t=$_.w; from_hub="HUB-$($_.from)"; to_hub="HUB-$($_.to)"
    last_hub_passed="HUB-$($_.last)"; remaining_route_id=$_.route; promised_arrival=(Stamp $_.promised)} })
$Sorted = @($script:RouteList | Sort-Object { $_.id })
Write-Csv 'routes.csv' @('route_id','from_hub','to_hub','via_hubs','segment_ids','distance_km') @($Sorted | ForEach-Object {
  $via = @($_.hubs | Select-Object -Skip 1 | ForEach-Object { "HUB-$_" }); $via = @($via | Select-Object -First ($via.Count - 1))
  @{route_id=$_.id; from_hub="HUB-$($_.from)"; to_hub="HUB-$($_.to)"; via_hubs=$(if ($via.Count) { $via -join ' ' } else { 'direct' })
    segment_ids=(($_.edges | ForEach-Object { SegId $_ }) -join ' '); distance_km=(Num $_.km)} })
$rtRows = @(); foreach ($r in $Sorted) { for ($w = 0; $w -lt $NWIN; $w++) {
  $rtRows += @{route_id=$r.id; depart_from=(Fmt ($T0 + $w * $STEP)); depart_before=(Fmt ($T0 + ($w + 1) * $STEP)); travel_minutes=$r.times[$w]} } }
Write-Csv 'route_times.csv' @('route_id','depart_from','depart_before','travel_minutes') $rtRows

# ---------------------------------------------------------------- start-up note for the Project
$note = @"
# SAER Smart Shipment Coordinator: Project start-up note

ALL DATA IN THIS PROJECT IS FICTIONAL AND FOR DEMONSTRATION ONLY. Place names are real. Customers, carriers,
trucks, requests, shipments, the incident and the truck-restriction windows are invented.

Scenario: $DayText, 08:00. All times are on this day, in 24-hour format.

## Files

| File | What it holds |
| --- | --- |
| hubs.csv | The 13 hubs. gate_booking_required says whether a pickup or delivery there needs a gate booking. |
| road_segments.csv | The 20 road segments between hubs, with distance, free-flow minutes and whether trucks are restricted. |
| restriction_windows.csv | Hours when trucks may not enter restricted segments. |
| incidents.csv | Road incidents active in the scenario. |
| routes.csv | Route options between hub pairs. A pair has one or two routes. |
| route_times.csv | Travel minutes for each route, by departure window. |
| customers.csv | Customer names in English and Arabic. |
| cargo_rules.csv | For each cargo class: the truck type it needs, the weight limit, and required documents. |
| trucks.csv | Every truck, its type, capacity, where it is and whether it is available. |
| shipment_requests.csv | New requests as they arrived, in free text. |
| documents.csv | Documents on file for each request and their status. |
| active_shipments.csv | Shipments already on the road at 08:00. |

## Working rules

Intake
1. From each message extract: customer, cargo class, weight in tonnes, pickup hub, delivery hub, deadline, channel.
2. Process requests in request_id order.

Compliance. A request is planned only if all of these hold. Otherwise it is not planned and is listed for the
dispatcher with the reason.
3. Weight is not above max_weight_t for the cargo class.
4. If the cargo class has hazmat = yes, documents.csv has a hazmat_permit for the request with status valid.
5. If the pickup hub or the delivery hub has gate_booking_required = yes, documents.csv has a gate_booking for
   the request with status confirmed.

Truck
6. A truck qualifies if status is available, truck_type equals required_truck_type, capacity_t is at least the
   weight, and it has not already been given to an earlier request in this plan.
7. Among qualifying trucks choose the one with the fewest travel minutes from current_hub to the pickup hub at
   08:00. A truck already at the pickup hub counts as 0 minutes. On a tie choose the lowest truck_id.
8. If no truck qualifies, say "not found" and list the request for the dispatcher.

Travel time
9. Travel minutes come from route_times.csv only. Use the row whose window contains the departure time:
   depart_from is included, depart_before is not.
10. When a hub pair has two routes, use the one with fewer travel minutes in that window.
11. travel_minutes already includes waiting for truck restrictions and the effect of incidents. Add nothing.

Departure time
12. The departure options are 08:00, 08:30, 09:00, 09:30, 10:00, 10:30 and 11:00.
13. For each option: the truck leaves its current hub at the option time and drives to the pickup hub. Loading
    takes $LOAD minutes, also when the truck is already there. The main trip starts when loading ends.
    Arrival = option time + travel to pickup + $LOAD + main trip minutes. Total = arrival - option time.
14. Among the options that arrive by the deadline, find the shortest total. Choose the earliest option whose
    total is no more than 4 minutes above that shortest total.
15. If no option arrives by the deadline, apply rule 14 to all options and tell the dispatcher the deadline is missed.
16. Margin = deadline - arrival, in minutes.

Delay check on shipments in progress
17. Each active shipment is at last_hub_passed at 08:00.
    Expected arrival = 08:00 + travel_minutes of remaining_route_id in the 08:00 window.
18. Delay = expected arrival - promised_arrival. A shipment is at risk when the delay is more than 10 minutes.
19. Cause: if the remaining route uses a segment listed in incidents.csv, the cause is that incident.
    Otherwise the cause is congestion.
20. Alternative: the other route in routes.csv with the same from_hub and to_hub, if there is one.
    Saving = current travel minutes - alternative travel minutes in the 08:00 window.
    Propose the alternative only when the saving is 4 minutes or more.

Escalate to the dispatcher, with the reason
21. Any planned request with hazmat cargo.
22. Any planned request with a margin under 20 minutes.
23. Any at-risk shipment with a delay over 45 minutes, or with hazmat cargo.

Customer notices
24. One booking confirmation for each planned request and one delay notice for each at-risk shipment.
    Each is written in Arabic and in English and includes the request or shipment number and the expected arrival time.
25. Notices are drafts. Nothing is sent before the dispatcher approves.

General
26. Use these files only. When something is not in them, say "not found" and do not guess.
"@
Save-Text (Join-Path $OutDir '00_startup_note.md') $note

# ---------------------------------------------------------------- demo task and expected result (kept outside the Project)
$task = @"
Today's date: $DayText. The time is 08:00.
Using only the demonstration data in the Project, and following the working rules in 00_startup_note.md:
1. Process every request in shipment_requests.csv.
2. Check every shipment in active_shipments.csv for delay.
3. Draft the customer notices.
Write the final output in four parts: (1) the delivery plan table, (2) shipments at risk of delay with cause and
proposed action, (3) draft customer notices in Arabic and English, (4) what needs the dispatcher's decision.
Dispatcher replies, in order: (1) "Approved. Apply the proposed reroutes and send the notices."
"@
Save-Text (Join-Path $Root 'demo_task.txt') $task

$hn = { param($id) $HubBy[$id].en }
$x = New-Object Text.StringBuilder
[void]$x.AppendLine("# Expected result for the demo task ($DayText, 08:00)")
[void]$x.AppendLine(''); [void]$x.AppendLine('Computed by build_data.ps1 from the same tables and rules the agents use. Do not upload this file to the Project.')
[void]$x.AppendLine(''); [void]$x.AppendLine('## 1. Delivery plan'); [void]$x.AppendLine('')
[void]$x.AppendLine('| Request | Customer | Cargo | Truck | Depart | Route | Arrive | Deadline | Margin | Escalate |')
[void]$x.AppendLine('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')
foreach ($p in $Plan) { if (-not $p.plan) { continue }; $r = $p.req; $k = $p.plan.pick; $mg = $r.deadline - $k.arr
  $esc = @(); if ($Cargo[$r.cargo].haz -eq 'yes') { $esc += 'hazmat' }; if ($mg -lt 20) { $esc += 'margin under 20' }
  [void]$x.AppendLine("| $($r.id) | $($Customers[$r.cus - 1][0]) | $($r.w) t $($Cargo[$r.cargo].en) | $($p.truck.id) | $(Fmt $k.dep) | $($k.route.id) | $(Fmt $k.arr) | $(Fmt $r.deadline) | $mg min | $(if ($esc.Count) { $esc -join ', ' } else { 'no' }) |") }
[void]$x.AppendLine(''); [void]$x.AppendLine('How each plan was reached:')
foreach ($p in $Plan) { if (-not $p.plan) { continue }; $r = $p.req; $k = $p.plan.pick; $n0 = $p.plan.now
  $dh = if ($k.dh -gt 0) { "drives $($k.dh) min from $(& $hn $p.truck.hub) to the pickup" } else { 'is already at the pickup' }
  $why = if ($k.dep -eq $n0.dep) { 'Leaving at 08:00 is the best option.' } else { "Leaving at 08:00 would take $($n0.total) min in total; leaving at $(Fmt $k.dep) takes $($k.total) min." }
  [void]$x.AppendLine("- $($r.id): $($p.candidates) qualifying truck(s). $($p.truck.id) $dh. Main trip starts $(Fmt $k.mdep), $($k.main) min on $($k.route.id) ($(($k.route.hubs | ForEach-Object { & $hn $_ }) -join ' > ')). $why") }
[void]$x.AppendLine(''); [void]$x.AppendLine('## 2. Shipments at risk of delay'); [void]$x.AppendLine('')
[void]$x.AppendLine('| Shipment | Customer | Remaining route | Promised | Expected | Delay | Cause | Proposed action | Escalate |')
[void]$x.AppendLine('| --- | --- | --- | --- | --- | --- | --- | --- | --- |')
foreach ($d in $Delays) { if (-not $d.risk) { continue }; $s = $d.s
  $actn = if ($d.alt) { "reroute to $($d.alt.id), saves $($d.save) min, new arrival $(Fmt ($d.exp - $d.save))" } else { 'no faster route, keep the route and notify the customer' }
  [void]$x.AppendLine("| $($s.id) | $($Customers[$s.cus - 1][0]) | $($s.route) | $(Fmt $s.promised) | $(Fmt $d.exp) | $($d.delay) min | $($d.cause) | $actn | $(if ($d.esc) { 'yes' } else { 'no' }) |") }
[void]$x.AppendLine(''); [void]$x.AppendLine('Not at risk: ' + ((@($Delays | Where-Object { -not $_.risk }) | ForEach-Object { "$($_.s.id) ($(-$_.delay) min ahead of its promised time)" }) -join ', ') + '.')
[void]$x.AppendLine(''); [void]$x.AppendLine('## 3. Draft customer notices'); [void]$x.AppendLine('')
$np = @($Plan | Where-Object { $_.plan }).Count; $nd = @($Delays | Where-Object { $_.risk }).Count
[void]$x.AppendLine("$np booking confirmations (one per planned request) and $nd delay notices (one per at-risk shipment), each in Arabic and English. The wording is the agent's own; check that each has the right number, customer and arrival time.")
[void]$x.AppendLine(''); [void]$x.AppendLine("## 4. For the dispatcher's decision"); [void]$x.AppendLine('')
foreach ($p in $Plan) { if ($p.plan) { continue }; [void]$x.AppendLine("- $($p.req.id) ($($Customers[$p.req.cus - 1][0])): not planned, $($p.reason).") }
foreach ($p in $Plan) { if (-not $p.plan) { continue }; $r = $p.req; $mg = $r.deadline - $p.plan.pick.arr
  if ($Cargo[$r.cargo].haz -eq 'yes') { [void]$x.AppendLine("- $($r.id): planned, hazmat cargo needs approval.") }
  if ($mg -lt 20) { [void]$x.AppendLine("- $($r.id): planned, margin is only $mg min.") } }
foreach ($d in $Delays) { if ($d.esc) { [void]$x.AppendLine("- $($d.s.id): delay $($d.delay) min" + $(if ($Cargo[$d.s.cargo].haz -eq 'yes') { ', hazmat cargo.' } else { ', over 45 min.' })) } }
Save-Text (Join-Path $Root 'expected_results.md') $x.ToString()

# ---------------------------------------------------------------- consistency checks
$fail = New-Object System.Collections.ArrayList
function Check($ok, $msg) { if (-not $ok) { [void]$fail.Add($msg) } }
Check ($script:AllText.IndexOf([char]0x00B7) -lt 0) 'a middle dot appears in the output'
Check (@($Trucks | ForEach-Object { $_.id } | Sort-Object -Unique).Count -eq $Trucks.Count) 'duplicate truck id'
Check (@($Requests | ForEach-Object { $_.id } | Sort-Object -Unique).Count -eq $Requests.Count) 'duplicate request id'
Check (@($script:RouteList | ForEach-Object { $_.id } | Sort-Object -Unique).Count -eq $script:RouteList.Count) 'duplicate route id'
foreach ($r in $script:RouteList) {
  $at = $r.from; foreach ($i in $r.edges) { $e = $Edges[$i]; if ($e.a -eq $at) { $at = $e.b } elseif ($e.b -eq $at) { $at = $e.a } else { Check $false "route $($r.id) is not connected" } }
  Check ($at -eq $r.to) "route $($r.id) does not end at its destination"
  Check (@($r.times | Where-Object { $_ -le 0 }).Count -eq 0) "route $($r.id) has a non-positive time"
}
foreach ($t in $Trucks) { Check ($HubBy.ContainsKey($t.hub)) "truck $($t.id) is at an unknown hub" }
foreach ($s in $Active) {
  $tk = @($Trucks | Where-Object { $_.id -eq $s.trk })[0]
  Check ($tk -and $tk.status -eq 'on trip' -and $tk.hub -eq $s.last) "active shipment $($s.id) does not match its truck"
  Check ($tk.type -eq $Cargo[$s.cargo].type -and $tk.cap -ge $s.w) "active shipment $($s.id) is on the wrong truck type"
}
$usedT = @($Plan | Where-Object { $_.truck } | ForEach-Object { $_.truck.id })
Check (@($usedT | Sort-Object -Unique).Count -eq $usedT.Count) 'a truck is assigned twice'
$by = @{}; foreach ($p in $Plan) { $by[$p.req.id] = $p }
Check ($by['REQ-104'].reason -eq 'hazmat permit not received') 'REQ-104 should fail on the hazmat permit'
Check ($by['REQ-105'].reason -like 'no available*') 'REQ-105 should have no available truck'
foreach ($id in 'REQ-101', 'REQ-102', 'REQ-103', 'REQ-106', 'REQ-107') {
  $p = $by[$id]; Check ($null -ne $p.plan -and -not $p.plan.missed) "$id should be planned within its deadline"
  if ($p.plan) { $mg = $p.req.deadline - $p.plan.pick.arr
    if ($id -eq 'REQ-106') { Check ($mg -ge 5 -and $mg -le 17) "REQ-106 margin $mg should be clearly under 20" } else { Check ($mg -ge 25) "$id margin $mg should be clearly 20 or more" } }
}
foreach ($d in $Delays) { Check ([math]::Abs($d.delay - 10) -gt 3 -and [math]::Abs($d.delay - 45) -gt 3) "$($d.s.id) delay $($d.delay) is too close to a threshold"
  Check ($d.save -lt 2 -or $d.save -ge 7) "$($d.s.id) reroute saving $($d.save) is too close to the 4 minute threshold" }
Check (@($Delays | Where-Object { $_.risk -and $_.alt }).Count -ge 1) 'no at-risk shipment has a useful reroute'
Check (@($Delays | Where-Object { $_.risk -and -not $_.alt }).Count -ge 1) 'no at-risk shipment without a reroute'
Check (@($Delays | Where-Object { -not $_.risk }).Count -ge 2) 'too few on-time shipments'

"Scenario: $DayText 08:00"
$script:Counts.GetEnumerator() | ForEach-Object { '{0,-26} {1,4} rows' -f $_.Key, $_.Value }
if ($fail.Count) { "`nCHECKS FAILED:"; $fail | ForEach-Object { "  - $_" }; exit 1 }
"`nAll consistency checks passed."

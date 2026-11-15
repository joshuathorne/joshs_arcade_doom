# Compile the mod against every installed port and report the real minimum
# version.
#
# This exists because the version a mod DECLARES and the version it actually
# needs are different numbers, and nothing checks that they agree. This tree
# declared `version "4.12"` while overriding WorldHitscanFired, which arrived
# in 4.14.0 - so every player on 4.12 or 4.13 got a hard load failure reading
# "Attempt to override non-existent virtual function", which does not tell them
# to upgrade and does not name the mod's requirement.
#
# Run it after touching anything that overrides an engine virtual, derives from
# an engine class, or calls a recently added native.
#
#   powershell -File tools\port_matrix.ps1
#   powershell -File tools\port_matrix.ps1 -Target path\to\thing.pk3
#
# A FAIL with no reason is almost always the version directive doing its job:
# that message goes to the engine's own console window and is captured by
# neither stdout nor stderr. Run that one port by hand to read it.
#
# EXPECTED, as of the floor being 4.12.0:
#   4.12.2 and up   OK
#   4.11.3, 4.10.0  FAIL on the version directive - correct, they cannot run
#                   VisualThinker, which the comic word system is built on
param(
	[string]$Target = (Join-Path $PSScriptRoot ".."),
	[string]$Iwad   = "E:\M.Doom\Source Ports\DOOM2.WAD",
	# Archives that must load BEFORE the target. The PDA framework is its
	# own mod now and this mod subclasses its widgets, so without it every
	# port "fails" with "Unable to resolve PDA_Grid as a type" - which is
	# the harness being out of date, not a version problem. Leaving this
	# unset reported 0 of 9 ports loading.
	[string[]]$Before = @()
)

$Target = (Resolve-Path $Target).Path

# Default the prerequisite to the PDA sitting beside the target, in whichever
# form the target itself is - a source directory next to a source directory,
# a pk3 next to a pk3.
if($Before.Count -eq 0){
	$sib = if($Target -like "*.pk3"){ Join-Path (Split-Path $Target) "pda.pk3" }
		   else { Join-Path (Split-Path $Target) "pda" }
	if(Test-Path $sib){ $Before = @((Resolve-Path $sib).Path) }
}
foreach($b in $Before){ "prereq:   {0}" -f $b }

# Newest first, so the common case fails fast.
$ports = @(
	@("E:\M.Doom\Source Ports\UZDoom 5.0.3\uzdoom.exe", "UZDoom 5.0.3"),
	@("E:\M.Doom\Source Ports\UZDoom 4.14.3\uzdoom.exe", "UZDoom 4.14.3"),
	@("E:\M.Doom\Source Ports\GZDoom 4.14.2\gzdoom.exe", "GZDoom 4.14.2"),
	@("E:\M.Doom\Source Ports\GZDoom 4.14.0\gzdoom.exe", "GZDoom 4.14.0"),
	@("E:\M.Doom\Source Ports\GZDoom 4.13.1\gzdoom.exe", "GZDoom 4.13.1"),
	@("E:\M.Doom\Source Ports\GZDoom 4.12.2\gzdoom.exe", "GZDoom 4.12.2"),
	@("E:\M.Doom\Source Ports\GZDoom 4.11.3\gzdoom.exe", "GZDoom 4.11.3"),
	@("E:\M.Doom\Source Ports\GZDoom 4.10.0\gzdoom.exe", "GZDoom 4.10.0"),

	# README promises "any recent fork", so the forks are part of the claim.
	@("E:\M.Doom\Source Ports\VKDoom\vkdoom.exe", "VKDoom")
)

# Only readable when the target is a directory; a pk3 keeps it inside the zip.
$zs = Join-Path $Target "zscript.txt"
if(Test-Path $zs){
	$declared = (Select-String -Path $zs -Pattern '^version\s+"([\d.]+)"' |
				 Select-Object -First 1)
	if($declared){ "declared: version {0}" -f $declared.Matches[0].Groups[1].Value }
}
"target:   {0}" -f $Target
""

$okCount = 0
$tested  = 0
$failed  = @()

foreach($p in $ports){
	if(-not (Test-Path $p[0])){ "{0,-16} -     not installed" -f $p[1]; continue }
	$tested++

	$tag = ($p[1] -replace '[^\w]','_')
	$log = Join-Path $env:TEMP ("portmatrix_" + $tag + ".log")
	$errlog = Join-Path $env:TEMP ("portmatrix_" + $tag + ".err")
	Remove-Item $log, $errlog -ErrorAction SilentlyContinue

	$q = { param($s) '"' + $s + '"' }
	$ini = Join-Path $env:TEMP "portmatrix.ini"

	$args = @("-iwad", (& $q $Iwad))
	foreach($b in $Before){ $args += @("-file", (& $q $b)) }
	$args += @("-file", (& $q $Target),
			  "-norun", "-nosound", "-nomusic",
			  "-config", (& $q $ini), "-stdout")

	# BOTH streams. The version-directive refusal goes to STDERR while ordinary
	# script errors go to stdout, so capturing only stdout reported a port that
	# had politely refused as an "unknown failure".
	$proc = Start-Process -FilePath $p[0] -ArgumentList $args -PassThru `
			-RedirectStandardOutput $log -RedirectStandardError $errlog

	for($i = 0; $i -lt 90; $i++){
		if(-not (Get-Process -Id $proc.Id -ErrorAction SilentlyContinue)){ break }
		if(Select-String -Path $log -Pattern "D_CheckNetGame" -Quiet `
		   -ErrorAction SilentlyContinue){ break }
		Start-Sleep -Milliseconds 400
	}

	# Settle before reading. The engine prints "Execution could not continue"
	# BEFORE the reason, so reading the moment that appears caught the break
	# line and not the explanation - which reported two refusing ports as OK.
	Start-Sleep -Milliseconds 700
	Get-Process -Id $proc.Id -ErrorAction SilentlyContinue |
		Stop-Process -Force -ErrorAction SilentlyContinue

	$t  = (Get-Content $log -Raw -ErrorAction SilentlyContinue)
	$t += (Get-Content $errlog -Raw -ErrorAction SilentlyContinue)
	if(-not $t){ $t = "" }

	if($t -match "D_CheckNetGame"){
		"{0,-16} OK" -f $p[1]
		$okCount++
	}
	elseif($t -match "ZScript version ([\d.]+) is required"){
		# The polite refusal: the version directive did its job.
		"{0,-16} FAIL  version directive requires {1}" -f $p[1], $matches[1]
		$failed += $p[1]
	}
	else {
		# The rude one: a real API the port does not have. THIS is the case the
		# matrix is for - it means the declared version is a lie.
		$lines = @($t -split "`n" | Where-Object {
			$_ -match ", line \d+: " -and $_ -notmatch '"translation" line 1'
		})
		# A version-directive refusal reaches NEITHER redirected handle - the
		# engine writes it to its own console window - so an empty capture
		# means "refused, reason on screen" rather than "no idea". Chasing the
		# stream was not worth more time: OK/FAIL and the lowest loading port
		# are what this gate is for.
		$why = if($lines.Count -gt 0) { $lines[0] }
			   else { "refused - reason printed to the port's own console" }
		$why = ($why -replace '^.*?:([^:]*\.txt, line)', '$1').Trim()
		"{0,-16} FAIL  {1}" -f $p[1], $why
		$failed += $p[1]
	}
}

""
# Not "lowest": the list ends with the FORKS, which are not version-ordered
# against GZDoom at all. A count plus the failures is the honest summary.
"{0} of {1} tested ports load." -f $okCount, $tested
if($failed.Count -gt 0){ "refused: {0}" -f ($failed -join ", ") }

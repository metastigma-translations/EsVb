[CmdletBinding()]
param(
    [switch]$UpdateSource,
    [string]$SourceRoot = 'E:\EsVbBuild\EsVb-indexless-build-src-fresh',
    [string]$BuildDirectory = 'build-indexless-win64',
    [string]$CueName = 'Epica_Stella_(Japan).cue'
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PackageRoot = (Resolve-Path -LiteralPath $PSScriptRoot).Path.TrimEnd('\')
$SourceRoot = [System.IO.Path]::GetFullPath($SourceRoot).TrimEnd('\')
$BuildRoot = [System.IO.Path]::GetFullPath((Join-Path $SourceRoot $BuildDirectory))
$Branch = 'feature/external-fmv-mp4'
$MinimumRequiredCommit = 'e189a1f37325dcf7c7b5218a69b6c9749c493cc2'
$ExpectedPsxRecomp = 'b55dd44151ba76cc5c2d8ba8ee32cec34e527300'
$ExpectedRecompUi = '027080943a8df2a54e3162dce42f722389a8aa29'
$ExpectedRbengine = '28a2a472986a7d692d0378a22e756b0936413507'
$ExpectedGameExeSha256 = 'c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a'
$ToolchainBin = Join-Path $SourceRoot 'toolchain\latest\bin'
$PythonExe = Join-Path $env:LOCALAPPDATA 'EsVbBuildTools\Python-3.14.11\python.exe'
$CMakeExe = Join-Path $ToolchainBin 'cmake.exe'
$NinjaExe = Join-Path $ToolchainBin 'ninja.exe'
$LogRoot = Join-Path $PackageRoot '_build_helper_logs'
$TimeTag = Get-Date -Format 'yyyyMMdd-HHmmss'
$LogPath = Join-Path $LogRoot "EsVb-update-$TimeTag.log"
$ZipPath = Join-Path (Split-Path -Parent $PackageRoot) 'EsVb-Windows-x64-FMV-INDEXLESS.zip'
$HashPath = "$ZipPath.sha256"
$TempStage = Join-Path $env:TEMP "EsVb-stage-$TimeTag"
$TranscriptStarted = $false

function Write-Info([string]$Message) { Write-Host "[EsVb] $Message" -ForegroundColor Cyan }
function Write-Check([string]$Message) { Write-Host "[OK] $Message" -ForegroundColor Green }
function Fail([string]$Message) { throw $Message }

function Invoke-Logged {
    param(
        [Parameter(Mandatory=$true)][string]$FilePath,
        [Parameter(Mandatory=$true)][string[]]$Arguments,
        [Parameter(Mandatory=$true)][string]$Label
    )
    Write-Info $Label
    Write-Host ('> ' + $FilePath + ' ' + ($Arguments -join ' '))
    & $FilePath @Arguments 2>&1 | Tee-Object -FilePath $LogPath -Append
    $rc = $LASTEXITCODE
    if ($rc -ne 0) { Fail "$Label failed with exit code $rc. Full output: $LogPath" }
}

function Invoke-Git {
    param([string[]]$Arguments, [string]$Label)
    Write-Info $Label
    $output = & git -C $SourceRoot @Arguments 2>&1
    $rc = $LASTEXITCODE
    if ($output) { $output | Tee-Object -FilePath $LogPath -Append | Out-Host }
    if ($rc -ne 0) { Fail "Git command failed ($Label, exit $rc). No reset/clean was attempted. See $LogPath" }
    return (($output | ForEach-Object { [string]$_ }) -join [Environment]::NewLine).Trim()
}

function Get-CacheValue([string]$CachePath, [string]$Name) {
    $match = Select-String -LiteralPath $CachePath -Pattern "^$([regex]::Escape($Name)):[^=]*=(.*)$" | Select-Object -First 1
    if ($null -eq $match) { return $null }
    return $match.Matches[0].Groups[1].Value.Trim()
}

function Assert-SamePath([string]$Left, [string]$Right, [string]$What) {
    $a = [System.IO.Path]::GetFullPath($Left).TrimEnd('\')
    $b = [System.IO.Path]::GetFullPath($Right).TrimEnd('\')
    if (-not [string]::Equals($a, $b, [System.StringComparison]::OrdinalIgnoreCase)) {
        Fail "$What mismatch. Expected '$b', found '$a'. Refusing to regenerate or relocate the existing cache."
    }
}

function Get-FileSha256([string]$Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Test-Amd64Pe([string]$Path) {
    $stream = [System.IO.File]::Open($Path, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::Read)
    try {
        $reader = New-Object -TypeName System.IO.BinaryReader -ArgumentList $stream
        if ($stream.Length -lt 256 -or $reader.ReadUInt16() -ne 0x5A4D) { return $false }
        $stream.Position = 0x3c
        $peOffset = $reader.ReadInt32()
        if ($peOffset -lt 64 -or $peOffset -gt ($stream.Length - 96)) { return $false }
        $stream.Position = $peOffset
        if ($reader.ReadUInt32() -ne 0x00004550) { return $false }
        $machine = $reader.ReadUInt16()
        $sectionCount = $reader.ReadUInt16()
        $stream.Position = $peOffset + 24
        $optionalMagic = $reader.ReadUInt16()
        $stream.Position = $peOffset + 24 + 68
        $subsystem = $reader.ReadUInt16()
        return ($machine -eq 0x8664 -and $optionalMagic -eq 0x20b -and $subsystem -eq 2)
    }
    finally { $stream.Dispose() }
}

function Get-CueTrackFiles([string]$CuePath) {
    $cueDir = [System.IO.Path]::GetDirectoryName([System.IO.Path]::GetFullPath($CuePath))
    $text = Get-Content -LiteralPath $CuePath -Raw
    $matches = [regex]::Matches($text, '(?im)^\s*FILE\s+(?:"([^"]+)"|(\S+))\s+')
    if ($matches.Count -eq 0) { Fail "No FILE entries found in CUE: $CuePath" }
    $result = @()
    foreach ($m in $matches) {
        $name = if ($m.Groups[1].Success) { $m.Groups[1].Value } else { $m.Groups[2].Value }
        $path = if ([System.IO.Path]::IsPathRooted($name)) { [System.IO.Path]::GetFullPath($name) } else { [System.IO.Path]::GetFullPath((Join-Path $cueDir $name)) }
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { Fail "CUE track is missing: $path" }
        Assert-SamePath (Split-Path -Parent $path) $cueDir 'CUE FILE track directory'
        $result += $path
    }
    return ($result | Select-Object -Unique)
}

function Update-SourceBranch {
    if (-not (Test-Path -LiteralPath (Join-Path $SourceRoot '.git'))) {
        Fail "SourceRoot is not an existing Git checkout: $SourceRoot"
    }
    $dirty = & git -C $SourceRoot -c diff.ignoreSubmodules=all status --porcelain --untracked-files=no 2>&1
    if ($LASTEXITCODE -ne 0) { Fail "Unable to inspect EsVb source status: $dirty" }
    if ($dirty) {
        Fail "EsVb root has tracked local modifications. Nothing was overwritten. Commit/stash those root files manually, then rerun. Submodule patch changes are intentionally ignored by this check."
    }
    Invoke-Git @('fetch','origin',"refs/heads/feature/external-fmv-mp4:refs/remotes/origin/feature/external-fmv-mp4") 'Fetch latest feature branch'
    & git -C $SourceRoot merge-base --is-ancestor $MinimumRequiredCommit "refs/remotes/origin/$Branch"
    if ($LASTEXITCODE -ne 0) { Fail "Remote branch does not contain required patch-migration fix $MinimumRequiredCommit. Refusing to build an older runtime." }
    $currentBranch = (& git -C $SourceRoot branch --show-current 2>&1).Trim()
    $localBranchExists = $false
    & git -C $SourceRoot show-ref --verify --quiet "refs/heads/$Branch"
    if ($LASTEXITCODE -eq 0) { $localBranchExists = $true }
    if ($currentBranch -ne $Branch) {
        if ($localBranchExists) {
            Invoke-Git @('switch',$Branch) "Switch to $Branch"
        }
        else {
            Invoke-Git @('switch','-c',$Branch,'--track',"origin/$Branch") "Create local tracking branch $Branch"
        }
    }
    Invoke-Git @('merge','--ff-only',"origin/$Branch") 'Fast-forward source to latest feature branch (no reset)'
    $head = Invoke-Git @('rev-parse','HEAD') 'Read updated source revision'
    $remoteHead = Invoke-Git @('rev-parse',"origin/$Branch") 'Read remote source revision'
    if ($head -ne $remoteHead) { Fail "Local branch is not at the fetched remote HEAD ($remoteHead)." }
    Write-Check "EsVb source updated to $head"
}

try {
    New-Item -ItemType Directory -Force -Path $LogRoot | Out-Null
    New-Item -ItemType File -Force -Path $LogPath | Out-Null
    Start-Transcript -LiteralPath (Join-Path $LogRoot "Transcript-$TimeTag.txt") -Force | Out-Null
    $TranscriptStarted = $true

    Write-Host ''
    Write-Host 'EsVb Windows Update Helper' -ForegroundColor White
    Write-Host "PackageRoot : $PackageRoot"
    Write-Host "SourceRoot  : $SourceRoot"
    Write-Host "BuildCache  : $BuildRoot"
    Write-Host "Branch      : $Branch (latest origin HEAD)"
    Write-Host 'Safety      : no git reset / git clean / cache deletion / second checkout'
    Write-Host ''

    if (-not (Test-Path -LiteralPath $SourceRoot -PathType Container)) { Fail "SourceRoot does not exist: $SourceRoot" }
    if (-not (Test-Path -LiteralPath (Join-Path $SourceRoot '.git'))) { Fail "SourceRoot is not a Git checkout: $SourceRoot" }
    if ($UpdateSource) { Update-SourceBranch }
    else {
        $branchNow = (& git -C $SourceRoot branch --show-current 2>&1).Trim()
        if ($branchNow -ne $Branch) { Fail "Current checkout branch is '$branchNow', expected '$Branch'. Run BUILD_ESVB_WITH_EXISTING_CACHE.bat to fetch/update first." }
        $headNow = (& git -C $SourceRoot rev-parse HEAD 2>&1).Trim()
        & git -C $SourceRoot merge-base --is-ancestor $MinimumRequiredCommit HEAD
        if ($LASTEXITCODE -ne 0) { Fail "Current checkout does not contain required migration fix $MinimumRequiredCommit." }
        Write-Check "Using current source revision $headNow (no fetch requested)"
    }
    $SourceHead = (& git -C $SourceRoot rev-parse HEAD 2>&1).Trim()

    $submoduleChecks = @(
        @{ Path='psxrecomp'; Sha=$ExpectedPsxRecomp },
        @{ Path='recomp-ui'; Sha=$ExpectedRecompUi },
        @{ Path='psxrecomp\lib\retcomm-rbengine'; Sha=$ExpectedRbengine }
    )
    foreach ($item in $submoduleChecks) {
        $subPath = Join-Path $SourceRoot $item.Path
        if (-not (Test-Path -LiteralPath $subPath -PathType Container)) { Fail "Required existing submodule is missing: $subPath. This helper will not reinitialize or replace submodules." }
        $subHead = (& git -C $subPath rev-parse HEAD 2>&1).Trim()
        if ($LASTEXITCODE -ne 0 -or $subHead -ne $item.Sha) { Fail "Submodule pin mismatch at $($item.Path): expected $($item.Sha), found $subHead. No submodule update/reset was attempted." }
        Write-Check "$($item.Path) pin $subHead"
    }

    $gameExeInput = Join-Path $SourceRoot 'inputs\SLPS_014.65'
    if (-not (Test-Path -LiteralPath $gameExeInput -PathType Leaf)) { Fail "Required local game input is missing: $gameExeInput" }
    $inputHash = Get-FileSha256 $gameExeInput
    if ($inputHash -ne $ExpectedGameExeSha256) { Fail "inputs\SLPS_014.65 SHA-256 mismatch: $inputHash. Refusing to build with a different game input." }
    Write-Check "Local PS-X EXE input SHA-256 $inputHash"

    $mainDispatcher = Join-Path $SourceRoot 'generated\SLPS_014.65_dispatch.c'
    $mainShards = @(Get-ChildItem -LiteralPath (Join-Path $SourceRoot 'generated') -Filter 'SLPS_014.65_full_*.c' -File -ErrorAction Stop)
    $overlayDir = Join-Path $SourceRoot 'generated\overlays'
    $overlayDispatcher = Join-Path $overlayDir 'overlays_static.c'
    $overlayShards = @(Get-ChildItem -LiteralPath $overlayDir -Filter 'overlays_static_*.c' -File -ErrorAction Stop)
    if (-not (Test-Path -LiteralPath $mainDispatcher) -or $mainShards.Count -ne 37) { Fail "Generated game C is incomplete (expected dispatcher + 37 main shards; found $($mainShards.Count)). This helper does not regenerate or delete generated C." }
    if (-not (Test-Path -LiteralPath $overlayDispatcher) -or $overlayShards.Count -ne 4) { Fail "Generated static overlays are incomplete (expected dispatcher + 4 shards; found $($overlayShards.Count))." }
    Write-Check 'Generated game C: dispatcher + 37 full-C shards; static overlays: dispatcher + 4 shards'

    $cuePath = Join-Path $PackageRoot $CueName
    if (-not (Test-Path -LiteralPath $cuePath -PathType Leaf)) { Fail "Place $CueName beside this BAT file: $PackageRoot" }
    $cueTracks = @(Get-CueTrackFiles $cuePath)
    Write-Check "CUE validated; $($cueTracks.Count) FILE track(s) exist beside the BAT files"

    $packageExe = Join-Path $PackageRoot 'EsVb.exe'
    if (-not (Test-Path -LiteralPath $packageExe -PathType Leaf)) { Fail "Existing package EsVb.exe not found: $packageExe. The helper requires an old EXE to back up before replacement." }

    $cacheFile = Join-Path $BuildRoot 'CMakeCache.txt'
    $buildNinja = Join-Path $BuildRoot 'build.ninja'
    if (-not (Test-Path -LiteralPath $cacheFile -PathType Leaf) -or -not (Test-Path -LiteralPath $buildNinja -PathType Leaf)) {
        Fail "Existing Ninja cache is missing under $BuildRoot. This helper will not create a fresh build directory or another source checkout."
    }
    $generator = Get-CacheValue $cacheFile 'CMAKE_GENERATOR'
    $cacheHome = Get-CacheValue $cacheFile 'CMAKE_HOME_DIRECTORY'
    $systemName = Get-CacheValue $cacheFile 'CMAKE_SYSTEM_NAME'
    $buildType = Get-CacheValue $cacheFile 'CMAKE_BUILD_TYPE'
    if ($generator -ne 'Ninja') { Fail "Existing cache generator is '$generator', expected Ninja." }
    Assert-SamePath $cacheHome $SourceRoot 'CMake cache source root'
    if ($systemName -ne 'Windows') { Fail "Existing cache CMAKE_SYSTEM_NAME is '$systemName', expected Windows." }
    if ($buildType -ne 'Release') { Fail "Existing cache build type is '$buildType', expected Release." }
    $makeProgram = Get-CacheValue $cacheFile 'CMAKE_MAKE_PROGRAM'
    if ($makeProgram -and -not (Test-Path -LiteralPath $makeProgram -PathType Leaf)) { Fail "Cached Ninja executable does not exist: $makeProgram" }
    if (-not (Test-Path -LiteralPath $ToolchainBin -PathType Container) -or -not (Test-Path -LiteralPath $CMakeExe -PathType Leaf)) { Fail "Expected existing toolchain/cmake not found at $ToolchainBin" }
    if (-not (Test-Path -LiteralPath $NinjaExe -PathType Leaf) -and -not $makeProgram) { Fail "Ninja not found in toolchain and CMAKE_MAKE_PROGRAM is empty." }
    if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) {
        $PythonExe = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
        if (-not $PythonExe) { Fail 'Python executable not found. Expected Python-3.14.11 under LOCALAPPDATA or python.exe on PATH.' }
    }
    $PythonDir = Split-Path -Parent $PythonExe
    $env:Path = "$ToolchainBin;$PythonDir;$env:Path"
    Write-Check "Existing Ninja Release/Windows cache verified; LTO setting retained: $(Get-CacheValue $cacheFile 'PSX_RUNTIME_IPO')"

    Invoke-Logged $CMakeExe @('-S',$SourceRoot,'-B',$BuildRoot) 'Reconfigure existing Ninja cache (preserving all cached compiler/LTO options)'
    Invoke-Logged $CMakeExe @('--build',$BuildRoot,'--target','psx-runtime','--config','Release','--parallel','2') 'Build full EsVb Windows x64 product'

    $candidates = @(
        (Join-Path $BuildRoot 'EsVb.exe'),
        (Join-Path $BuildRoot 'Release\EsVb.exe')
    ) | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf }
    if ($candidates.Count -eq 0) {
        $allCandidates = @(Get-ChildItem -LiteralPath $BuildRoot -Filter 'EsVb.exe' -File -Recurse -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notmatch '[\\/]CMakeFiles[\\/]' })
        if ($allCandidates.Count -eq 1) { $candidates = @($allCandidates[0].FullName) }
    }
    if ($candidates.Count -ne 1) { Fail "Could not identify exactly one built EsVb.exe under $BuildRoot. Found $($candidates.Count) candidate(s); refusing to guess." }
    $BuiltExe = [System.IO.Path]::GetFullPath([string]$candidates[0])
    if (-not (Test-Amd64Pe $BuiltExe)) { Fail "Built file is not a PE32+ AMD64 Windows GUI executable: $BuiltExe" }
    $builtBytes = [System.IO.File]::ReadAllBytes($BuiltExe)
    $builtAscii = [System.Text.Encoding]::ASCII.GetString($builtBytes).ToLowerInvariant()
    if (-not $builtAscii.Contains('mfplat.dll') -or -not $builtAscii.Contains('mfreadwrite.dll')) {
        Fail 'Built EsVb.exe is missing the expected Media Foundation imports (MFPlat.dll / MFReadWrite.dll). The old package executable remains untouched.'
    }
    $BuiltHash = Get-FileSha256 $BuiltExe
    $BuiltSize = (Get-Item -LiteralPath $BuiltExe).Length
    Write-Check "Built PE32+ AMD64 Windows GUI; Media Foundation imports present; SHA-256 $BuiltHash"

    $builtManifest = [System.IO.Path]::ChangeExtension($BuiltExe, '.execution.json')
    if (-not (Test-Path -LiteralPath $builtManifest -PathType Leaf)) { Fail "Build-published execution manifest is missing: $builtManifest" }
    $releaseStage = Join-Path $SourceRoot 'psxrecomp\tools\release_stage.py'
    if (-not (Test-Path -LiteralPath $releaseStage -PathType Leaf)) { Fail "Pinned release_stage.py not found: $releaseStage" }

    if (Test-Path -LiteralPath $TempStage) { Fail "Unexpected staging temp directory already exists: $TempStage" }
    New-Item -ItemType Directory -Path $TempStage | Out-Null
    Invoke-Logged $PythonExe @($releaseStage,'stage-mods','--build-path',(Split-Path -Parent $BuiltExe),'--stage',$TempStage,'--runtime-target','psx-runtime') 'Validate and stage exact build-published mod catalog'
    $stagedBundled = Join-Path $TempStage 'mods\bundled'
    if (-not (Test-Path -LiteralPath $stagedBundled -PathType Container)) { Fail 'Validated bundled mod catalog was not produced.' }
    $modCount = @(Get-ChildItem -LiteralPath $stagedBundled -Directory).Count
    if ($modCount -lt 1) { Fail 'Validated mod catalog is empty.' }

    $newSidecar = Join-Path $TempStage 'EsVb.execution.json'
    Invoke-Logged $PythonExe @($releaseStage,'stage-execution','--binary',$BuiltExe,'--manifest',$builtManifest,'--output',$newSidecar) 'Bind execution sidecar to the new executable'
    if (-not (Test-Path -LiteralPath $newSidecar -PathType Leaf)) { Fail 'Execution sidecar staging failed.' }

    $buildConfig = Join-Path (Split-Path -Parent $BuiltExe) 'game.toml'
    if (-not (Test-Path -LiteralPath $buildConfig -PathType Leaf)) { $buildConfig = Join-Path $SourceRoot 'game.toml' }
    if (-not (Test-Path -LiteralPath $buildConfig -PathType Leaf)) { Fail 'game.toml was not found beside the product or in SourceRoot.' }

    $backupExe = Join-Path $PackageRoot "EsVb.exe.backup-$TimeTag"
    Copy-Item -LiteralPath $packageExe -Destination $backupExe
    $backupHash = Get-FileSha256 $backupExe
    Copy-Item -LiteralPath $BuiltExe -Destination $packageExe -Force
    Copy-Item -LiteralPath $newSidecar -Destination (Join-Path $PackageRoot 'EsVb.execution.json') -Force
    Copy-Item -LiteralPath $buildConfig -Destination (Join-Path $PackageRoot 'game.toml') -Force
    $packageBundled = Join-Path $PackageRoot 'mods\bundled'
    $preparedBundled = Join-Path (Join-Path $PackageRoot 'mods') ".bundled-new-$TimeTag"
    New-Item -ItemType Directory -Force -Path (Join-Path $PackageRoot 'mods') | Out-Null
    Copy-Item -LiteralPath $stagedBundled -Destination $preparedBundled -Recurse -Force
    if (Test-Path -LiteralPath $packageBundled) {
        $modsBackup = Join-Path $LogRoot "mods-bundled-backup-$TimeTag"
        Move-Item -LiteralPath $packageBundled -Destination $modsBackup
    }
    Move-Item -LiteralPath $preparedBundled -Destination $packageBundled

    $packageHash = Get-FileSha256 $packageExe
    if ($packageHash -ne $BuiltHash) { Fail 'Copied package EsVb.exe differs from the verified build output.' }
    if ($backupHash -eq $packageHash) { Write-Info 'New EXE is byte-identical to the previous EXE (build still verified).' }

    $revisionFile = Join-Path $PackageRoot 'BUILD_SOURCE_REVISION.txt'
    @(
        'EsVb Windows x64 indexless STELLA build',
        "EsVb branch: $Branch",
        "EsVb source commit: $SourceHead",
        "PSXRecomp pin: $ExpectedPsxRecomp",
        "recomp-ui pin: $ExpectedRecompUi",
        "rbengine pin: $ExpectedRbengine",
        "Build cache: $BuildDirectory (existing Ninja cache reused)",
        "Built executable: EsVb.exe ($BuiltSize bytes)",
        "EsVb.exe SHA-256: $BuiltHash",
        "Previous EsVb.exe backup: $(Split-Path -Leaf $backupExe)",
        "Previous EsVb.exe SHA-256: $backupHash",
        "Bundled mod packages: $modCount",
        "CUE checked: $CueName",
        "Build date UTC: $([DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ'))"
    ) | Set-Content -LiteralPath $revisionFile -Encoding UTF8

    if (Test-Path -LiteralPath $ZipPath) {
        $zipBackup = "$ZipPath.backup-$TimeTag"
        Copy-Item -LiteralPath $ZipPath -Destination $zipBackup
        Write-Info "Previous ZIP backed up to $zipBackup"
    }
    if (Test-Path -LiteralPath $ZipPath) { Remove-Item -LiteralPath $ZipPath -Force }
    Add-Type -AssemblyName System.IO.Compression
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $cueSet = @{}
    $cueSet[[System.IO.Path]::GetFullPath($cuePath).ToLowerInvariant()] = $true
    foreach ($track in $cueTracks) { $cueSet[[System.IO.Path]::GetFullPath($track).ToLowerInvariant()] = $true }
    $excludeNames = @(
        'BUILD_ESVB_WITH_EXISTING_CACHE.bat',
        'BUILD_INDEXLESS_STELLA_WINDOWS.bat',
        'BUILD_INDEXLESS_STELLA_WINDOWS.ps1',
        'BUILD_HELPER_README_RU.txt'
    )
    $fileList = @(Get-ChildItem -LiteralPath $PackageRoot -File -Recurse | Sort-Object FullName)
    $zipStream = [System.IO.File]::Open($ZipPath,[System.IO.FileMode]::CreateNew,[System.IO.FileAccess]::ReadWrite,[System.IO.FileShare]::None)
    $archive = New-Object System.IO.Compression.ZipArchive($zipStream,[System.IO.Compression.ZipArchiveMode]::Create,$false)
    $entriesAdded = 0
    try {
        foreach ($file in $fileList) {
            $full = [System.IO.Path]::GetFullPath($file.FullName)
            if ($cueSet.ContainsKey($full.ToLowerInvariant())) { continue }
            if ($excludeNames -contains $file.Name) { continue }
            if ($file.FullName.StartsWith($LogRoot,[System.StringComparison]::OrdinalIgnoreCase)) { continue }
            if ($file.Name -like 'EsVb.exe.backup-*') { continue }
            if ($file.Name -like '*.zip' -or $file.Name -like '*.zip.backup-*' -or $file.Name -like '*.sha256') { continue }
            $relative = $full.Substring($PackageRoot.Length).TrimStart('\').Replace('\','/')
            if (-not $relative) { continue }
            $entry = $archive.CreateEntry($relative,[System.IO.Compression.CompressionLevel]::Optimal)
            $inStream = [System.IO.File]::OpenRead($full)
            $outStream = $entry.Open()
            try { $inStream.CopyTo($outStream) }
            finally { $outStream.Dispose(); $inStream.Dispose() }
            $entriesAdded++
        }
    }
    finally {
        $archive.Dispose()
        $zipStream.Dispose()
    }
    if ($entriesAdded -lt 1) { Fail 'No package files were written to the portable ZIP.' }

    $readArchive = [System.IO.Compression.ZipFile]::OpenRead($ZipPath)
    try {
        $exeEntry = $readArchive.GetEntry('EsVb.exe')
        if ($null -eq $exeEntry) { Fail 'Portable ZIP does not contain root EsVb.exe.' }
        $exeEntryStream = $exeEntry.Open()
        try {
            $zipExeHash = [System.Security.Cryptography.SHA256]::Create().ComputeHash($exeEntryStream)
            $zipExeHashHex = ([System.BitConverter]::ToString($zipExeHash)).Replace('-','').ToLowerInvariant()
        }
        finally { $exeEntryStream.Dispose() }
        if ($zipExeHashHex -ne $BuiltHash) { Fail 'EsVb.exe inside the ZIP does not match the verified build output.' }
        $forbiddenZipNames = @($CueName) + @($cueTracks | ForEach-Object { [System.IO.Path]::GetFileName($_) })
        foreach ($entry in $readArchive.Entries) {
            if ($forbiddenZipNames -contains $entry.FullName) { Fail "Original CUE/BIN track unexpectedly included in ZIP: $($entry.FullName)" }
            $stream = $entry.Open()
            try { $stream.CopyTo([System.IO.Stream]::Null) }
            finally { $stream.Dispose() }
        }
        $zipEntryCount = $readArchive.Entries.Count
    }
    finally { $readArchive.Dispose() }
    $zipHash = Get-FileSha256 $ZipPath
    "$zipHash  $(Split-Path -Leaf $ZipPath)" | Set-Content -LiteralPath $HashPath -Encoding ASCII

    Write-Host ''
    Write-Host 'BUILD AND PACKAGE SUCCESS' -ForegroundColor Green
    Write-Host "Source commit : $SourceHead"
    Write-Host "Executable    : $packageExe"
    Write-Host "EXE SHA-256   : $BuiltHash"
    Write-Host "EXE size      : $BuiltSize bytes"
    Write-Host "Backup        : $backupExe"
    Write-Host "Portable ZIP  : $ZipPath"
    Write-Host "ZIP SHA-256   : $zipHash"
    Write-Host "ZIP entries   : $zipEntryCount"
    Write-Host "Build log     : $LogPath"
    Write-Host ''
}
catch {
    Write-Host ''
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    if (Test-Path -LiteralPath $LogPath) { Write-Host "Log: $LogPath" }
    exit 1
}
finally {
    if (Test-Path -LiteralPath $TempStage) {
        Remove-Item -LiteralPath $TempStage -Recurse -Force -ErrorAction SilentlyContinue
    }
    if ($TranscriptStarted) { Stop-Transcript | Out-Null }
}
exit 0

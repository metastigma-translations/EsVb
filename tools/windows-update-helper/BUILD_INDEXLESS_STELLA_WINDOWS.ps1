[CmdletBinding()]
param(
    [switch]$UpdateSource,
    [string]$SourceRoot = '',
    [string]$BuildDirectory = 'build-indexless-win64',
    [string]$PythonPath = '',
    [string]$CueName = 'Epica_Stella_(Japan).cue'
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PackageRoot = (Resolve-Path -LiteralPath $PSScriptRoot).Path.TrimEnd('\')
$Branch = 'feature/external-fmv-mp4'
$MinimumRequiredCommit = 'e189a1f37325dcf7c7b5218a69b6c9749c493cc2'
$ExpectedPsxRecomp = 'b55dd44151ba76cc5c2d8ba8ee32cec34e527300'
$ExpectedRecompUi = '027080943a8df2a54e3162dce42f722389a8aa29'
$ExpectedRbengine = '28a2a472986a7d692d0378a22e756b0936413507'
$ExpectedGameExeSha256 = 'c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a'
$BuildRoot = ''
$FreshBuild = $false
$PythonExe = ''
$Cli = ''
$Config = ''
$ReleaseStage = ''
$RepoUrl = 'https://github.com/metastigma-translations/EsVb.git'
$PythonPrefix = @()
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

function Invoke-NativeCaptured {
    param([Parameter(Mandatory=$true)][string]$FilePath,[Parameter(Mandatory=$true)][string[]]$Arguments)
    # Windows PowerShell 5.1 turns native stderr into ErrorRecords. Temporarily
    # use Continue, capture both streams, restore the caller preference, then
    # use the native exit code as the only success/failure signal.
    $previousPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $nativeOutput = @(& $FilePath @Arguments 2>&1)
        $nativeExitCode = $LASTEXITCODE
    } catch { $nativeOutput = @($_); $nativeExitCode = 1 }
    finally { $ErrorActionPreference = $previousPreference }
    $lines = @($nativeOutput | ForEach-Object { [string]$_ })
    return [pscustomobject]@{ ExitCode = [int]$nativeExitCode; Output = [string[]]$lines }
}

function Invoke-Logged {
    param([Parameter(Mandatory=$true)][string]$FilePath,[Parameter(Mandatory=$true)][string[]]$Arguments,[Parameter(Mandatory=$true)][string]$Label)
    Write-Info $Label
    Write-Host ('> ' + $FilePath + ' ' + ($Arguments -join ' '))
    Write-Info "Live process output is streamed below and appended to: $LogPath"

    # Do NOT use Invoke-NativeCaptured here: that helper buffers the entire
    # native process until exit, making long CMake/Ninja operations look hung.
    # Stream stdout + stderr line-by-line while retaining PS 5.1 compatibility.
    $previousPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & $FilePath @Arguments 2>&1 | Tee-Object -FilePath $LogPath -Append | Out-Host
        $nativeExitCode = $LASTEXITCODE
    }
    catch {
        $nativeExitCode = 1
        Write-Host "Native process launch/streaming error: $($_.Exception.Message)" -ForegroundColor Red
    }
    finally {
        $ErrorActionPreference = $previousPreference
    }
    if ($null -eq $nativeExitCode) { $nativeExitCode = 1 }
    if ($nativeExitCode -ne 0) { Fail "$Label failed with exit code $nativeExitCode. Full output: $LogPath" }
}

function Invoke-Git {
    param([string[]]$Arguments,[string]$Label,[string]$WorkingDirectory = $SourceRoot)
    Write-Info $Label
    $gitArguments = @('-C',$WorkingDirectory) + $Arguments
    $result = Invoke-NativeCaptured -FilePath 'git' -Arguments $gitArguments
    if ($result.Output.Count -gt 0) { $result.Output | Tee-Object -FilePath $LogPath -Append | Out-Host }
    if ($result.ExitCode -ne 0) { Fail "Git command failed ($Label, exit $($result.ExitCode)). No reset/clean was attempted. See $LogPath" }
    return ($result.Output -join [Environment]::NewLine).Trim()
}

function Test-GitAncestor {
    param([string]$Ancestor,[string]$Descendant,[string]$WorkingDirectory = $SourceRoot)
    $result = Invoke-NativeCaptured -FilePath 'git' -Arguments @('-C',$WorkingDirectory,'merge-base','--is-ancestor',$Ancestor,$Descendant)
    return ($result.ExitCode -eq 0)
}

function Get-CacheValue([string]$CachePath, [string]$Name) {
    $match = Select-String -LiteralPath $CachePath -Pattern "^$([regex]::Escape($Name)):[^=]*=(.*)$" | Select-Object -First 1
    if ($null -eq $match) { return $null }
    return $match.Matches[0].Groups[1].Value.Trim()
}

function Assert-WindowsCMakeTarget([string]$SystemName, [string]$HostSystemName) {
    # CMAKE_SYSTEM_NAME is not necessarily a cache entry for native builds.
    # An empty value means "use the host platform"; accept that only when the
    # cached host identity (if present) and the actual running host are Windows.
    if (-not [string]::IsNullOrWhiteSpace($SystemName)) {
        if ($SystemName -ne 'Windows') {
            Fail "Existing cache CMAKE_SYSTEM_NAME is '$SystemName', expected Windows."
        }
        return
    }
    if (-not [string]::IsNullOrWhiteSpace($HostSystemName) -and $HostSystemName -ne 'Windows') {
        Fail "Existing cache CMAKE_HOST_SYSTEM_NAME is '$HostSystemName', expected Windows."
    }
    if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
        Fail 'CMAKE_SYSTEM_NAME is unset and the current host is not Windows; refusing to assume a Windows target.'
    }
    Write-Check 'CMAKE_SYSTEM_NAME is unset; using the native Windows host platform.'
}

function Test-EsVbSourceRoot([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) { return $false }
    return (Test-Path -LiteralPath (Join-Path $Path '.git')) -and (Test-Path -LiteralPath (Join-Path $Path 'CMakeLists.txt') -PathType Leaf)
}

function Resolve-SourceRoot([string]$RequestedPath) {
    $configured = $RequestedPath
    if ([string]::IsNullOrWhiteSpace($configured) -and -not [string]::IsNullOrWhiteSpace($env:ESVB_SOURCE_ROOT)) {
        $configured = $env:ESVB_SOURCE_ROOT
    }
    if ([string]::IsNullOrWhiteSpace($configured)) {
        # Keep the large source checkout beside the portable game folder, never inside its ZIP.
        $configured = Join-Path (Split-Path -Parent $PackageRoot) 'EsVb-indexless-build-src'
    }
    $candidate = [System.IO.Path]::GetFullPath($configured.Trim('"'))
    if (Test-Path -LiteralPath $candidate) {
        if (-not (Test-EsVbSourceRoot $candidate)) {
            Fail "SourceRoot exists but is not an EsVb Git checkout: $candidate. The helper will not overwrite or delete it."
        }
    }
    return $candidate.TrimEnd('\')
}

function Resolve-BuildRoot([string]$RequestedDirectory,[string]$ResolvedSourceRoot) {
    $configured = $RequestedDirectory
    if ([string]::IsNullOrWhiteSpace($configured)) { $configured = $env:ESVB_BUILD_DIR }
    if ([string]::IsNullOrWhiteSpace($configured)) { $configured = 'build-indexless-win64' }
    if ([System.IO.Path]::IsPathRooted($configured)) {
        $candidate = [System.IO.Path]::GetFullPath($configured)
    } else {
        $candidate = [System.IO.Path]::GetFullPath((Join-Path $ResolvedSourceRoot $configured))
    }
    $cache = Join-Path $candidate 'CMakeCache.txt'
    if (Test-Path -LiteralPath $cache -PathType Leaf) {
        $cacheHome = Get-CacheValue $cache 'CMAKE_HOME_DIRECTORY'
        if (-not [string]::IsNullOrWhiteSpace($cacheHome)) {
            Assert-SamePath $cacheHome $ResolvedSourceRoot 'Existing CMake cache source root'
        }
        $generator = Get-CacheValue $cache 'CMAKE_GENERATOR'
        if (-not [string]::IsNullOrWhiteSpace($generator) -and $generator -ne 'Ninja') {
            Fail "Build directory contains a '$generator' cache, expected Ninja. Existing cache was left untouched; choose another -BuildDirectory."
        }
        $systemName = Get-CacheValue $cache 'CMAKE_SYSTEM_NAME'
        $hostSystemName = Get-CacheValue $cache 'CMAKE_HOST_SYSTEM_NAME'
        Assert-WindowsCMakeTarget -SystemName $systemName -HostSystemName $hostSystemName
        Write-Check "Existing Ninja cache found and will be reused: $candidate"
    } else {
        Write-Info "No CMake cache found. A new Ninja Release cache will be configured automatically: $candidate"
    }
    return $candidate.TrimEnd('\')
}

function Resolve-Python([string]$RequestedPath) {
    $candidates = @()
    $configured = $RequestedPath
    if ([string]::IsNullOrWhiteSpace($configured)) { $configured = $env:ESVB_PYTHON }
    if (-not [string]::IsNullOrWhiteSpace($configured)) {
        $prefix = @()
        if ([System.IO.Path]::GetFileName($configured) -ieq 'py.exe') { $prefix = @('-3') }
        $candidates += @{ Path=$configured; Prefix=$prefix }
    } else {
        $launcher = Get-Command 'py.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($launcher -and $launcher.Source) {
            $listed = Invoke-NativeCaptured -FilePath $launcher.Source -Arguments @('-0p')
            $versions = @()
            foreach ($obj in @($listed.Output)) {
                $line = [string]$obj
                if ($line -match '^\s*(?:-V:|-)(?<major>\d+)\.(?<minor>\d+)(?:-[^\s]+)?\s') {
                    $major=[int]$Matches['major']; $minor=[int]$Matches['minor']
                    if ($major -gt 3 -or ($major -eq 3 -and $minor -ge 11)) {
                        $versions += [pscustomobject]@{ Major=$major; Minor=$minor }
                    }
                }
            }
            foreach ($v in @($versions | Sort-Object Major,Minor -Descending)) {
                $candidates += @{ Path=$launcher.Source; Prefix=@('-{0}.{1}' -f $v.Major,$v.Minor) }
            }
        }
        foreach ($name in @('python.exe','python3.exe')) {
            $cmd = Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($cmd -and $cmd.Source) { $candidates += @{ Path=$cmd.Source; Prefix=@() } }
        }
    }
    foreach ($candidate in $candidates) {
        if (-not (Test-Path -LiteralPath $candidate.Path -PathType Leaf)) { continue }
        $probeArgs = @($candidate.Prefix)+@('-c','import sys; print(sys.version); raise SystemExit(0 if sys.version_info >= (3, 11) else 1)')
        $probe = Invoke-NativeCaptured -FilePath $candidate.Path -Arguments $probeArgs
        if ($probe.ExitCode -eq 0) {
            Write-Check "Python found: $($candidate.Path) $($probe.Output -join ' ')"
            return [pscustomobject]@{ Path=$candidate.Path; Prefix=[string[]]$candidate.Prefix }
        }
    }

    $version='3.14.11'
    $localAppData=[System.Environment]::GetFolderPath([System.Environment+SpecialFolder]::LocalApplicationData)
    if ([string]::IsNullOrWhiteSpace($localAppData)) { $localAppData=[System.IO.Path]::GetTempPath() }
    $pythonHome=Join-Path $localAppData 'EsVbBuildTools\Python-3.14.11'
    $pythonExe=Join-Path $pythonHome 'python.exe'
    if (-not (Test-Path -LiteralPath $pythonExe -PathType Leaf)) {
        Write-Info "Python 3.11+ is unavailable. Installing isolated CPython $version for this user."
        New-Item -ItemType Directory -Force -Path $pythonHome | Out-Null
        $installerPath=Join-Path ([System.IO.Path]::GetTempPath()) ('python-'+$version+'-'+[guid]::NewGuid().ToString('N')+'-amd64.exe')
        $installerUrl="https://www.python.org/ftp/python/$version/python-$version-amd64.exe"
        try {
            [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -Uri $installerUrl -OutFile $installerPath -UseBasicParsing
            $sig=Get-AuthenticodeSignature -FilePath $installerPath
            if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Python Software Foundation') {
                Fail 'Downloaded Python installer does not have a valid Python Software Foundation signature.'
            }
            $args=@('/quiet','InstallAllUsers=0','Include_launcher=0','Include_pip=1','Include_test=0','PrependPath=0','Shortcuts=0','AssociateFiles=0',('TargetDir="{0}"' -f $pythonHome))
            $proc=Start-Process -FilePath $installerPath -ArgumentList $args -Wait -PassThru
            if ($proc.ExitCode -ne 0 -and $proc.ExitCode -ne 3010) { Fail "Python installer failed with exit code $($proc.ExitCode)." }
        } finally {
            if (Test-Path -LiteralPath $installerPath) { Remove-Item -LiteralPath $installerPath -Force -ErrorAction SilentlyContinue }
        }
    }
    if (-not (Test-Path -LiteralPath $pythonExe -PathType Leaf)) { Fail "Python installer did not produce python.exe at $pythonExe" }
    $probe=Invoke-NativeCaptured -FilePath $pythonExe -Arguments @('-c','import sys; print(sys.version); raise SystemExit(0 if sys.version_info >= (3, 11) else 1)')
    if ($probe.ExitCode -ne 0) { Fail "Bootstrapped Python failed its version check: $($probe.Output -join ' ')" }
    Write-Check "Using isolated Python: $pythonExe"
    return [pscustomobject]@{ Path=$pythonExe; Prefix=[string[]]@() }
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

function Report-OptionalStaticOverlays([string]$GeneratedDirectory) {
    $overlayDir = Join-Path $GeneratedDirectory 'overlays'
    $dispatcher = Join-Path $overlayDir 'overlays_static.c'
    if (Test-Path -LiteralPath $dispatcher -PathType Leaf) {
        $shards = @(Get-ChildItem -LiteralPath $overlayDir -Filter 'overlays_static_*.c' -File -ErrorAction Stop)
        if ($shards.Count -eq 4) {
            Write-Check 'Optional static overlay C set is present (dispatcher + 4 shards).'
        }
        else {
            Write-Info "Optional static overlay C set is partial ($($shards.Count) shard(s)); preserving the established build flow and leaving handling to CMake."
        }
    }
    else {
        Write-Info 'Optional static overlay C set is absent; preserving the established build flow. CMake handles this as a non-fatal warning and builds the game with the dirty-RAM interpreter for those images.'
    }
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
    if (-not (Test-EsVbSourceRoot $SourceRoot)) { Fail "SourceRoot is not an existing EsVb Git checkout: $SourceRoot" }
    $dirty = Invoke-Git -Arguments @('-c','diff.ignoreSubmodules=all','status','--porcelain','--untracked-files=no') -Label 'Check source working tree'
    if ($dirty) { Fail 'EsVb root has tracked local modifications. Nothing was overwritten. Commit/stash those root files manually, then rerun. Submodule patch changes are intentionally ignored by this check.' }
    $fetchRefspec = 'refs/heads/' + $Branch + ':refs/remotes/origin/' + $Branch
    Invoke-Git -Arguments @('fetch','origin',$fetchRefspec) -Label 'Fetch latest feature branch'
    if (-not (Test-GitAncestor -Ancestor $MinimumRequiredCommit -Descendant ('refs/remotes/origin/' + $Branch))) { Fail "Remote branch does not contain required patch-migration fix $MinimumRequiredCommit. Refusing to build an older runtime." }
    $currentBranch = Invoke-Git -Arguments @('branch','--show-current') -Label 'Read current source branch'
    $branchCheck = Invoke-NativeCaptured -FilePath 'git' -Arguments @('-C',$SourceRoot,'show-ref','--verify','--quiet',('refs/heads/' + $Branch))
    $localBranchExists = ($branchCheck.ExitCode -eq 0)
    if ($currentBranch -ne $Branch) {
        if ($localBranchExists) { Invoke-Git -Arguments @('switch',$Branch) -Label "Switch to $Branch" }
        else { Invoke-Git -Arguments @('switch','-c',$Branch,'--track',('origin/' + $Branch)) -Label "Create local tracking branch $Branch" }
    }
    Invoke-Git -Arguments @('merge','--ff-only',('origin/' + $Branch)) -Label 'Fast-forward source to latest feature branch (no reset)'
    $head = Invoke-Git -Arguments @('rev-parse','HEAD') -Label 'Read updated source revision'
    $remoteHead = Invoke-Git -Arguments @('rev-parse',('origin/' + $Branch)) -Label 'Read remote source revision'
    if ($head -ne $remoteHead) { Fail "Local branch is not at the fetched remote HEAD ($remoteHead)." }
    Write-Check "EsVb source updated to $head"
}

function Ensure-SourceCheckout {
    if (Test-EsVbSourceRoot $SourceRoot) { return }
    if (Test-Path -LiteralPath $SourceRoot) {
        $children=@(Get-ChildItem -LiteralPath $SourceRoot -Force -ErrorAction SilentlyContinue)
        if ($children.Count -gt 0) {
            Fail "SourceRoot exists but is not a Git checkout and is not empty: $SourceRoot. Nothing was deleted."
        }
    }
    if (-not (Get-Command 'git.exe' -ErrorAction SilentlyContinue) -and -not (Get-Command 'git' -ErrorAction SilentlyContinue)) {
        Fail 'Git for Windows is required to download the EsVb source checkout. Install Git for Windows and rerun.'
    }
    $parent=Split-Path -Parent $SourceRoot
    if (-not (Test-Path -LiteralPath $parent -PathType Container)) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
    Write-Info "No source checkout found. Cloning $Branch beside the portable game folder."
    Invoke-Logged 'git' @('clone','--branch',$Branch,'--single-branch','--recurse-submodules',$RepoUrl,$SourceRoot) 'Clone EsVb source and initialize pinned submodules'
    if (-not (Test-EsVbSourceRoot $SourceRoot)) { Fail "Git clone did not produce a valid EsVb checkout: $SourceRoot" }
}

try {
    New-Item -ItemType Directory -Force -Path $LogRoot | Out-Null
    New-Item -ItemType File -Force -Path $LogPath | Out-Null
    Start-Transcript -LiteralPath (Join-Path $LogRoot "Transcript-$TimeTag.txt") -Force | Out-Null
    $TranscriptStarted=$true

    $SourceRoot=Resolve-SourceRoot -RequestedPath $SourceRoot
    $BuildRoot=Resolve-BuildRoot -RequestedDirectory $BuildDirectory -ResolvedSourceRoot $SourceRoot
    $BuildDirectory=$BuildRoot
    Ensure-SourceCheckout

    Write-Host ''
    Write-Host 'EsVb Windows indexless STELLA build' -ForegroundColor White
    Write-Host "Portable package : $PackageRoot"
    Write-Host "Source checkout  : $SourceRoot"
    Write-Host "Build directory  : $BuildRoot"
    Write-Host "Branch           : $Branch"
    Write-Host 'Bootstrap        : clone source if missing; initialize pins; generate game C from CUE'
    Write-Host 'Build cache      : reuse when present, create fresh Ninja cache when absent'
    Write-Host 'Safety           : no git reset / git clean / forced checkout / existing cache deletion'
    Write-Host ''

    if ($UpdateSource) {
        Update-SourceBranch
    } else {
        $branchNow=Invoke-Git -Arguments @('branch','--show-current') -Label 'Read current source branch'
        if ($branchNow -ne $Branch) {
            Fail "Source checkout is on '$branchNow', expected '$Branch'. Run BUILD_ESVB_WITH_EXISTING_CACHE.bat to fast-forward."
        }
        $headNow=Invoke-Git -Arguments @('rev-parse','HEAD') -Label 'Read current source revision'
        if (-not (Test-GitAncestor -Ancestor $MinimumRequiredCommit -Descendant 'HEAD')) {
            Fail "Source checkout lacks required migration fix $MinimumRequiredCommit. Run BUILD_ESVB_WITH_EXISTING_CACHE.bat."
        }
        $dirty=Invoke-Git -Arguments @('-c','diff.ignoreSubmodules=all','status','--porcelain','--untracked-files=no') -Label 'Check EsVb source working tree'
        if ($dirty) { Fail "EsVb source has tracked local modifications. Nothing was overwritten; inspect them before retrying." }
        Write-Check "Using source revision $headNow"
    }
    $SourceHead=Invoke-Git -Arguments @('rev-parse','HEAD') -Label 'Record source revision'

    $expectedFramework=Invoke-Git -Arguments @('rev-parse','HEAD:psxrecomp') -Label 'Read pinned PSXRecomp gitlink'
    if ($expectedFramework -ne $ExpectedPsxRecomp) {
        Fail "EsVb pins PSXRecomp at $expectedFramework, expected $ExpectedPsxRecomp. No submodule checkout was attempted."
    }
    $frameworkPath=Join-Path $SourceRoot 'psxrecomp'
    if (Test-Path -LiteralPath (Join-Path $frameworkPath '.git')) {
        $actualFramework=Invoke-Git -Arguments @('rev-parse','HEAD') -WorkingDirectory $frameworkPath -Label 'Read current PSXRecomp checkout'
        if ($actualFramework -ne $ExpectedPsxRecomp) {
            $frameworkDirty=Invoke-Git -Arguments @('status','--porcelain','--untracked-files=no') -WorkingDirectory $frameworkPath -Label 'Check PSXRecomp before pin initialization'
            if ($frameworkDirty) {
                Fail "PSXRecomp has local changes at $actualFramework, not required pin $ExpectedPsxRecomp. Preserving it; no submodule update was attempted."
            }
        }
    }
    Invoke-Git -Arguments @('submodule','sync','--recursive') -Label 'Synchronize pinned submodule URLs'
    Invoke-Git -Arguments @('submodule','update','--init','--recursive') -Label 'Initialize missing pinned submodules'

    $submoduleChecks=@(
        @{Path='psxrecomp';Sha=$ExpectedPsxRecomp},
        @{Path='recomp-ui';Sha=$ExpectedRecompUi},
        @{Path='psxrecomp\lib\retcomm-rbengine';Sha=$ExpectedRbengine}
    )
    foreach($item in $submoduleChecks) {
        $subPath=Join-Path $SourceRoot $item.Path
        if (-not (Test-Path -LiteralPath $subPath -PathType Container)) { Fail "Pinned submodule is missing: $subPath" }
        $subHead=Invoke-Git -Arguments @('rev-parse','HEAD') -WorkingDirectory $subPath -Label "Verify $($item.Path) submodule pin"
        if ($subHead -ne $item.Sha) { Fail "Submodule pin mismatch at $($item.Path): expected $($item.Sha), found $subHead. No reset was attempted." }
        Write-Check "$($item.Path) pin $subHead"
    }

    $packageBootExe=Join-Path $PackageRoot 'inputs\SLPS_014.65'
    $gameExeInput=Join-Path $SourceRoot 'inputs\SLPS_014.65'
    if (Test-Path -LiteralPath $packageBootExe -PathType Leaf) {
        $packageInputHash=Get-FileSha256 $packageBootExe
        if ($packageInputHash -ne $ExpectedGameExeSha256) {
            Fail "Portable inputs\SLPS_014.65 SHA-256 mismatch: $packageInputHash. Refusing an unknown game executable."
        }
        if (Test-Path -LiteralPath $gameExeInput -PathType Leaf) {
            $existingInputHash=Get-FileSha256 $gameExeInput
            if ($existingInputHash -ne $ExpectedGameExeSha256) { Fail "Source input has unexpected SHA-256 $existingInputHash. It was left untouched." }
        } else {
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $gameExeInput) | Out-Null
            Copy-Item -LiteralPath $packageBootExe -Destination $gameExeInput
        }
        Write-Check "Verified local PS-X EXE input SHA-256 $packageInputHash"
    } else {
        Write-Info 'No packaged SLPS_014.65 found; the disc preparation step will extract it from the supplied CUE/BIN.'
    }

    $cuePath=Join-Path $PackageRoot $CueName
    if (-not (Test-Path -LiteralPath $cuePath -PathType Leaf)) { Fail "Place $CueName beside this BAT file: $PackageRoot" }
    $cueTracks=@(Get-CueTrackFiles $cuePath)
    Write-Check "CUE validated; $($cueTracks.Count) FILE track(s) exist beside the BAT files"

    $packageExe=Join-Path $PackageRoot 'EsVb.exe'
    if (-not (Test-Path -LiteralPath $packageExe -PathType Leaf)) { Fail "Portable EsVb.exe not found: $packageExe" }

    $pythonInfo=Resolve-Python -RequestedPath $PythonPath
    $PythonExe=$pythonInfo.Path
    $PythonPrefix=@($pythonInfo.Prefix)
    $Cli=Join-Path $SourceRoot 'psxrecomp\psxrecomp_cli.py'
    $Config=Join-Path $SourceRoot 'game.toml'
    $ReleaseStage=Join-Path $SourceRoot 'psxrecomp\tools\release_stage.py'
    if (-not (Test-Path -LiteralPath $Cli -PathType Leaf)) { Fail "Pinned PSXRecomp CLI is missing: $Cli" }
    if (-not (Test-Path -LiteralPath $Config -PathType Leaf)) { Fail "EsVb game.toml is missing: $Config" }
    if (-not (Test-Path -LiteralPath $ReleaseStage -PathType Leaf)) { Fail "release_stage.py is missing: $ReleaseStage" }

    Write-Step 'Generate main game C from the local disc and build pinned recompiler emitters'
    Invoke-Logged $PythonExe (@($PythonPrefix)+@($Cli,'generate','--config',$Config,'--project-root',$SourceRoot,'--disc',$cuePath)) 'Generate main game C from CUE/BIN (downloads build toolchain if needed)'
    if (-not (Test-Path -LiteralPath $gameExeInput -PathType Leaf)) { Fail "Disc generation did not extract the boot EXE: $gameExeInput" }
    $inputHash=Get-FileSha256 $gameExeInput
    if ($inputHash -ne $ExpectedGameExeSha256) { Fail "Generated SLPS_014.65 SHA-256 mismatch: $inputHash. The CUE/BIN does not match the pinned game revision." }

    $generatedDir=Join-Path $SourceRoot 'generated'
    $mainDispatcher=Join-Path $generatedDir 'SLPS_014.65_dispatch.c'
    $mainShards=@(Get-ChildItem -LiteralPath $generatedDir -Filter 'SLPS_014.65_full_*.c' -File -ErrorAction Stop)
    if (-not (Test-Path -LiteralPath $mainDispatcher -PathType Leaf) -or $mainShards.Count -ne 37) {
        Fail "Game C generation is incomplete (expected dispatcher + 37 shards; found $($mainShards.Count))."
    }
    Write-Check "Generated main game C: dispatcher + $($mainShards.Count) shards"
    Report-OptionalStaticOverlays -GeneratedDirectory $generatedDir

    $FreshBuild=-not (Test-Path -LiteralPath (Join-Path $BuildRoot 'CMakeCache.txt') -PathType Leaf)
    if ($FreshBuild) {
        Write-Info "No CMake cache exists. PSXRecomp will download cmake-clang-v1 if needed and configure a new Ninja Release build: $BuildRoot"
    } else {
        Write-Check "Existing CMake cache found; PSXRecomp will reuse it: $BuildRoot"
    }
    Write-Step 'Build complete Windows x64 EsVb product (Release + runtime LTO; PGO disabled)'
    Invoke-Logged $PythonExe (@($PythonPrefix)+@(
        $Cli,'rebuild','--config',$Config,'--project-root',$SourceRoot,
        '--build-dir',$BuildRoot,'--target','psx-runtime','--exe-basename','EsVb',
        '--disc',$cuePath,'--no-pgo'
    )) 'Configure and build psx-runtime; a missing Ninja cache is created automatically'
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
    Invoke-Logged $PythonExe (@($PythonPrefix) + @($releaseStage,'stage-mods','--build-path',(Split-Path -Parent $BuiltExe),'--stage',$TempStage,'--runtime-target','psx-runtime')) 'Validate and stage exact build-published mod catalog'
    $stagedBundled = Join-Path $TempStage 'mods\bundled'
    if (-not (Test-Path -LiteralPath $stagedBundled -PathType Container)) { Fail 'Validated bundled mod catalog was not produced.' }
    $modCount = @(Get-ChildItem -LiteralPath $stagedBundled -Directory).Count
    if ($modCount -lt 1) { Fail 'Validated mod catalog is empty.' }

    $newSidecar = Join-Path $TempStage 'EsVb.execution.json'
    Invoke-Logged $PythonExe (@($PythonPrefix) + @($releaseStage,'stage-execution','--binary',$BuiltExe,'--manifest',$builtManifest,'--output',$newSidecar)) 'Bind execution sidecar to the new executable'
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

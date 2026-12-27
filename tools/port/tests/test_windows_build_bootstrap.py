from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[3]
BAT = ROOT / "tools" / "windows-build-helper" / "02_GENERATE_GAME_C_AND_BUILD.bat"
HELPER = ROOT / "tools" / "windows-build-helper" / "ESVB_BUILD_HELPER.ps1"


class WindowsBuildBootstrapTests(unittest.TestCase):
    def test_build_bat_calls_source_checkout_helper_directly(self):
        source = BAT.read_text(encoding="utf-8")
        self.assertIn(r"%~dp0..\\EsVb-indexless-build-src\\tools\\windows-build-helper\\ESVB_BUILD_HELPER.ps1", source)
        self.assertIn('if not exist "%SOURCE_HELPER%" goto source_missing', source)
        self.assertIn('-File "%SOURCE_HELPER%" -Mode Build', source)
        self.assertIn('Run 01_DOWNLOAD_ESVB_SOURCE_AND_TOOLS.bat first.', source)
        self.assertNotIn('-File "%~dp0ESVB_BUILD_HELPER.ps1"', source)

    def test_build_bat_fails_closed_instead_of_running_stale_game_helper(self):
        source = BAT.read_text(encoding="utf-8")
        self.assertIn('goto source_missing', source)
        self.assertIn('The build will not fall back', source)
        self.assertIn('set "RC=1"', source)

    def test_helper_records_loaded_path_and_startup_sha256(self):
        source = HELPER.read_text(encoding="utf-8-sig")
        self.assertIn("$script:HelperLoadedFrom = [IO.Path]::GetFullPath($PSCommandPath)", source)
        self.assertIn("$script:HelperLoadedSha256 = (Get-FileHash -LiteralPath $script:HelperLoadedFrom -Algorithm SHA256).Hash.ToLowerInvariant()", source)
        self.assertIn('Write-Host "Helper script : $script:HelperLoadedFrom"', source)
        self.assertIn('Write-Host "Helper SHA-256: $script:HelperLoadedSha256"', source)

    def test_helper_restarts_when_fast_forward_replaces_running_script(self):
        source = HELPER.read_text(encoding="utf-8-sig")
        self.assertIn("$sourceHelperHash = Get-Sha256 $sourceHelper", source)
        self.assertIn("$sameHelperPath -and $sourceHelperHash -eq $script:HelperLoadedSha256", source)
        self.assertIn("Restart helper because fast-forward updated the script already loaded by PowerShell", source)
        self.assertIn("$child = Invoke-NativeCommand -FilePath $hostCommand.Source -Arguments $childArguments", source)

    def test_helper_handoff_runs_after_source_fast_forward(self):
        source = HELPER.read_text(encoding="utf-8-sig")
        self.assertLess(source.index("    Prepare-Source"), source.index("    Invoke-SourceCheckoutHelper"))


if __name__ == "__main__":
    unittest.main()

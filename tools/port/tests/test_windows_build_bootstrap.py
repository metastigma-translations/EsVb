from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]
DOWNLOAD_BAT = ROOT / "tools" / "windows-build-helper" / "01_DOWNLOAD_ESVB_SOURCE_AND_TOOLS.bat"
BAT = ROOT / "tools" / "windows-build-helper" / "02_GENERATE_GAME_C_AND_BUILD.bat"
HELPER = ROOT / "tools" / "windows-build-helper" / "ESVB_BUILD_HELPER.ps1"
WORKFLOW = ROOT / ".github" / "workflows" / "live-cmake-output-patch.yml"
TOML_VALIDATOR = ROOT / "tools" / "windows-build-helper" / "validate_portable_toml.py"


class WindowsBuildBootstrapTests(unittest.TestCase):

    def test_portable_toml_validation_uses_a_script_file_not_inline_native_code(self):
        source = HELPER.read_text(encoding="utf-8-sig")
        normalize = source.split("function Normalize-PortableVideoConfig", 1)[1].split(
            "function Ensure-FmvHdLayout", 1
        )[0]
        self.assertIn("validate_portable_toml.py", normalize)
        self.assertIn("Invoke-Python @($tomlValidator,$ConfigPath)", normalize)
        self.assertNotIn("Invoke-Python @('-c'", normalize)
        self.assertTrue(TOML_VALIDATOR.is_file())

    def test_portable_toml_validator_accepts_valid_and_rejects_invalid_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = Path(temporary) / "game.toml"
            config.write_text(
                """[video]
renderer = "opengl"
offer_vulkan = true
""",
                encoding="utf-8",
            )
            valid = subprocess.run(
                [sys.executable, str(TOML_VALIDATOR), str(config)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(valid.returncode, 0, valid.stderr)
            self.assertIn("TOML syntax OK", valid.stdout)

            config.write_text(
                """[video]
renderer = "opengl"
[video]
offer_vulkan = true
""",
                encoding="utf-8",
            )
            invalid = subprocess.run(
                [sys.executable, str(TOML_VALIDATOR), str(config)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(invalid.returncode, 0)
            self.assertIn("TOML validation failed", invalid.stderr)

    def test_download_bat_prefers_source_checkout_helper_and_only_uses_bundle_as_bootstrap(self):
        source = DOWNLOAD_BAT.read_text(encoding="utf-8")
        self.assertIn(r'set "SOURCE_HELPER=%~dp0..\\EsVb-indexless-build-src\\tools\\windows-build-helper\\ESVB_BUILD_HELPER.ps1"', source)
        self.assertIn('if exist "%SOURCE_HELPER%" goto source_helper', source)
        self.assertIn('set "HELPER=%SOURCE_HELPER%"', source)
        self.assertIn('set "HELPER=%~dp0ESVB_BUILD_HELPER.ps1"', source)
        self.assertIn('if not exist "%HELPER%" goto helper_missing', source)
        self.assertIn('-File "%HELPER%" -Mode Download', source)
        self.assertNotIn('-File "%~dp0ESVB_BUILD_HELPER.ps1" -Mode Download', source)
        self.assertLess(source.index('if exist "%SOURCE_HELPER%" goto source_helper'), source.index('set "HELPER=%~dp0ESVB_BUILD_HELPER.ps1"'))
        self.assertLess(source.index('set "HELPER=%SOURCE_HELPER%"'), source.index('-File "%HELPER%" -Mode Download'))

    def test_build_bat_calls_source_checkout_helper_directly(self):
        source = BAT.read_text(encoding="utf-8")
        self.assertIn(r"%~dp0..\EsVb-indexless-build-src\tools\windows-build-helper\ESVB_BUILD_HELPER.ps1", source)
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

    def test_patch_regressions_run_after_portable_cmake_activation(self):
        source = HELPER.read_text(encoding="utf-8-sig")
        entrypoint = source[source.rfind(chr(10) + "try {" + chr(10)):]
        self.assertTrue(entrypoint, "PowerShell helper entrypoint was not found")
        toolchain_call = entrypoint.index("    Ensure-PortableToolchain")
        regression_call = entrypoint.index("    Test-FmvRuntimePatches")
        emitter_call = entrypoint.index("    Ensure-PsxRecompEmitters")
        self.assertLess(toolchain_call, regression_call)
        self.assertLess(regression_call, emitter_call)

        toolchain = source.split("function Ensure-PortableToolchain", 1)[1].split(
            "function Ensure-PsxRecompEmitters", 1
        )[0]
        self.assertIn("toolchain" + chr(92) + ".psxrecomp-bin", toolchain)
        self.assertIn("[IO.File]::ReadAllText($toolchainStamp).Trim()", toolchain)
        self.assertIn("Join-Path $toolchainBin 'cmake.exe'", toolchain)
        self.assertIn("$env:Path = $toolchainBin + ';' + $env:Path", toolchain)

    def test_windows_ci_checks_out_the_exact_pinned_psxrecomp_fixture(self):
        source = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("Checkout helper sources and pinned PSXRecomp fixture", source)
        self.assertIn("          submodules: true", source)
        self.assertIn("Verify the exact PSXRecomp pin on Windows", source)
        self.assertIn("b55dd44151ba76cc5c2d8ba8ee32cec34e527300", source)


if __name__ == "__main__":
    unittest.main()

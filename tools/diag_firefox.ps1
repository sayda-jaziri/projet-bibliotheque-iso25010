# Diagnostic : pourquoi le Firefox de Playwright ne démarre pas sur ce poste.
$fx = Get-ChildItem "$env:LOCALAPPDATA\ms-playwright" -Recurse -Filter firefox.exe | Select-Object -First 1
Write-Output "Executable : $($fx.FullName) ($($fx.Length) octets)"
Write-Output "Windows    : $((Get-CimInstance Win32_OperatingSystem).Caption) build $([Environment]::OSVersion.Version.Build)"
try {
    $p = Start-Process $fx.FullName -ArgumentList "--version" -PassThru -Wait -NoNewWindow -ErrorAction Stop
    Write-Output "Lancement direct : code $($p.ExitCode)"
} catch {
    Write-Output "Lancement direct : ECHEC -> $($_.Exception.Message)"
}

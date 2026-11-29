# Safe Local Credential Helper (Input Hidden — Never Stored in Git or Chat)
param(
    [ValidateSet("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY")]
    [string]$KeyName = "GEMINI_API_KEY"
)

$EnvPath = Join-Path $PSScriptRoot ".env"
$SecureVal = Read-Host -Prompt "Enter $KeyName (typing is hidden)" -AsSecureString
$BSTR = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecureVal)
try {
    $PlainVal = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($BSTR)
    if ([string]::IsNullOrWhiteSpace($PlainVal)) {
        Write-Host "No value entered. Aborted." -ForegroundColor Yellow
        exit 1
    }
    $Existing = @()
    if (Test-Path $EnvPath) {
        $Existing = Get-Content $EnvPath | Where-Object { $_ -notmatch "^$KeyName=" }
    }
    $Existing += "$KeyName=$PlainVal"
    Set-Content -Path $EnvPath -Value $Existing -Encoding UTF8
    Write-Host "Saved $KeyName safely to $EnvPath (ignored by .gitignore)." -ForegroundColor Green
} finally {
    [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($BSTR)
}

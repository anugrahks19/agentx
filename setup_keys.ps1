param(
    [ValidateSet("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY")]
    [string]$KeyName = "GEMINI_API_KEY"
)
$SubScript = Join-Path $PSScriptRoot "ps2-selling-to-machines-no-rezolve\ps2-selling-to-machines\setup_keys.ps1"
& $SubScript -KeyName $KeyName

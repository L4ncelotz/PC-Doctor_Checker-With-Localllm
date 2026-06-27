New-Item -ItemType Directory -Force data | Out-Null
New-Item -ItemType Directory -Force reports | Out-Null

# Drive
Get-PSDrive -PSProvider FileSystem |
Select Name,
@{N='FreeGB';E={[math]::Round($_.Free/1GB,2)}},
@{N='UsedGB';E={[math]::Round(($_.Used)/1GB,2)}} |
ConvertTo-Json |
Set-Content data\drives.json

# Startup
Get-CimInstance Win32_StartupCommand |
Select Name,Command |
ConvertTo-Json |
Set-Content data\startup.json

# Installed apps
Get-Package |
Select Name,Version |
ConvertTo-Json |
Set-Content data\apps.json

$summary = @{
    drives = Get-Content data\drives.json -Raw | ConvertFrom-Json
    startup = Get-Content data\startup.json -Raw | ConvertFrom-Json
    apps = Get-Content data\apps.json -Raw | ConvertFrom-Json
}

$summary | ConvertTo-Json -Depth 5 | Set-Content data\summary.json

$prompt = Get-Content prompts\analyze.txt -Raw
$json = Get-Content data\summary.json -Raw

($prompt + "`n`n" + $json) |
ollama run qwen3:8b |
Set-Content reports\report.md
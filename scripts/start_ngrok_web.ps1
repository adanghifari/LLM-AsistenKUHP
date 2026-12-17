[CmdletBinding()]
param(
    [ValidateRange(1024, 65535)]
    [int]$Port = 8000,

    [ValidateRange(60, 2000000000)]
    [int]$RequestsPerMinute = 600,

    [switch]$NoAuth
)

$ErrorActionPreference = "Stop"

$ngrok = Get-Command ngrok -ErrorAction SilentlyContinue
if (-not $ngrok) {
    throw "Ngrok CLI belum terpasang. Pasang ngrok, lalu jalankan skrip ini kembali."
}

$null = & $ngrok.Source config check 2>&1
if ($LASTEXITCODE -ne 0 -and -not $env:NGROK_AUTHTOKEN) {
    throw "Konfigurasi akun ngrok belum siap. Jalankan 'ngrok config add-authtoken YOUR_AUTHTOKEN' di terminal lokal, lalu ulangi. Jangan kirim token ke chat."
}

$localUrl = "http://127.0.0.1:$Port"
try {
    $null = Invoke-RestMethod -Uri "$localUrl/api/v1/health" -Method Get -TimeoutSec 10
    $null = Invoke-RestMethod -Uri $localUrl -Method Get -TimeoutSec 10
}
catch {
    throw "Website belum merespons di $localUrl. Jalankan backend sesuai docs/DEVELOPMENT.md terlebih dahulu. $($_.Exception.Message)"
}

$username = $null
$securePassword = $null
$password = $null
if (-not $NoAuth) {
    $username = (Read-Host "Username untuk akses demo").Trim()
    if ([string]::IsNullOrWhiteSpace($username) -or $username.Contains(":") -or $username -match '[\x00-\x1F\x7F]') {
        throw "Username wajib diisi dan tidak boleh mengandung titik dua atau karakter kontrol."
    }

    $securePassword = Read-Host "Password untuk akses demo (8-128 karakter)" -AsSecureString
    $password = [System.Net.NetworkCredential]::new("", $securePassword).Password
    if ($password.Length -lt 8 -or $password.Length -gt 128 -or $password -match '[\x00-\x1F\x7F]') {
        $securePassword.Dispose()
        throw "Password harus berisi 8-128 karakter tanpa karakter kontrol."
    }
}

$tempRoot = [System.IO.Path]::GetFullPath([System.IO.Path]::GetTempPath())
$policyDirectory = [System.IO.Path]::GetFullPath((Join-Path $tempRoot ("kuhp-ngrok-" + [guid]::NewGuid().ToString("N"))))
if (-not $policyDirectory.StartsWith($tempRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    if ($securePassword) { $securePassword.Dispose() }
    throw "Lokasi file sementara tidak valid."
}
$policyPath = Join-Path $policyDirectory "traffic-policy.yml"

try {
    [System.IO.Directory]::CreateDirectory($policyDirectory) | Out-Null

    $identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
    $systemSid = [System.Security.Principal.SecurityIdentifier]::new("S-1-5-18")
    $acl = [System.Security.AccessControl.DirectorySecurity]::new()
    $acl.SetAccessRuleProtection($true, $false)
    $acl.SetOwner($identity.User)
    $acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new(
        $identity.User,
        [System.Security.AccessControl.FileSystemRights]::FullControl,
        [System.Security.AccessControl.InheritanceFlags]::ContainerInherit -bor [System.Security.AccessControl.InheritanceFlags]::ObjectInherit,
        [System.Security.AccessControl.PropagationFlags]::None,
        [System.Security.AccessControl.AccessControlType]::Allow
    ))
    $acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new(
        $systemSid,
        [System.Security.AccessControl.FileSystemRights]::FullControl,
        [System.Security.AccessControl.InheritanceFlags]::ContainerInherit -bor [System.Security.AccessControl.InheritanceFlags]::ObjectInherit,
        [System.Security.AccessControl.PropagationFlags]::None,
        [System.Security.AccessControl.AccessControlType]::Allow
    ))
    Set-Acl -LiteralPath $policyDirectory -AclObject $acl

    $actionLines = [System.Collections.Generic.List[string]]::new()
    if (-not $NoAuth) {
        $credentialYaml = ConvertTo-Json -InputObject ($username + ':' + $password) -Compress
        @(
            '      - type: basic-auth'
            '        config:'
            '          realm: "Asisten KUHP demo"'
            '          credentials:'
            "            - $credentialYaml"
        ) | ForEach-Object { $actionLines.Add($_) }
    }
    @(
        '      - type: rate-limit'
        '        config:'
        '          name: "Asisten KUHP per-client request limit"'
        '          algorithm: sliding_window'
        "          capacity: $RequestsPerMinute"
        '          rate: "60s"'
        '          bucket_key:'
        '            - "conn.client_ip"'
        '      - type: remove-headers'
        '        config:'
        '          headers:'
        '            - origin'
        '            - authorization'
        '      - type: add-headers'
        '        config:'
        '          headers:'
        "            host: $($localUrl.Replace('http://', ''))"
        "            origin: $localUrl"
    ) | ForEach-Object { $actionLines.Add($_) }
    $newLine = [System.Environment]::NewLine
    $policy = "on_http_request:" + $newLine + "  - actions:" + $newLine + ($actionLines -join $newLine) + $newLine
    $utf8WithoutBom = [System.Text.UTF8Encoding]::new($false)
    [System.IO.File]::WriteAllText($policyPath, $policy, $utf8WithoutBom)

    $password = $null
    if ($securePassword) {
        $securePassword.Dispose()
        $securePassword = $null
    }
    if ($NoAuth) {
        Write-Warning "Basic Auth nonaktif; siapa pun yang memiliki URL dapat membuka dan mengubah riwayat demo bersama."
        Write-Host "Memulai tunnel HTTPS ke $localUrl tanpa login, batas $RequestsPerMinute request/menit per IP, dan inspector lokal nonaktif."
    }
    else {
        Write-Host "Memulai tunnel HTTPS ke $localUrl dengan Basic Auth, batas $RequestsPerMinute request/menit per IP, dan inspector lokal nonaktif."
        Write-Host "Bagikan username dan password hanya kepada kolaborator tepercaya."
    }
    Write-Host "Ctrl+C menghentikan tunnel."
    & $ngrok.Source http $Port --traffic-policy-file $policyPath --inspect=false
    if ($LASTEXITCODE -ne 0) {
        throw "Ngrok berhenti dengan exit code $LASTEXITCODE."
    }
}
finally {
    $password = $null
    if ($securePassword) {
        $securePassword.Dispose()
    }
    if (Test-Path -LiteralPath $policyPath) {
        Remove-Item -LiteralPath $policyPath -Force
    }
    if (Test-Path -LiteralPath $policyDirectory) {
        Remove-Item -LiteralPath $policyDirectory -Force
    }
}

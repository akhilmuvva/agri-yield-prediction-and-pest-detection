$base = 'http://127.0.0.1:8000'
$session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
Write-Output 'Fetching admin login page to get CSRF token...'
$loginPage = Invoke-WebRequest -Uri "$base/admin/login/" -WebSession $session -UseBasicParsing
$ct = $null
if ($loginPage.Content -match 'name="csrfmiddlewaretoken" value="([^"]+)"') {
    $ct = $matches[1]; Write-Output "Found csrf token: $ct"
} else {
    Write-Output 'Failed to find csrf token in login page'; exit 1
}

# Perform login
$form = @{ 'username' = 'admin'; 'password' = 'Passw0rd!'; 'csrfmiddlewaretoken' = $ct; 'next' = '/admin/' }
$headers = @{ 'Referer' = "$base/admin/login/" }
Write-Output 'Posting admin login...'
$resp = Invoke-WebRequest -Uri "$base/admin/login/" -Method Post -Body $form -WebSession $session -Headers $headers -UseBasicParsing
Write-Output 'Login response status object:'
if ($resp -ne $null) { Write-Output $resp.StatusCode; Write-Output 'Response length:' ($resp.Content.Length) }

# Dump session cookies for debugging
Write-Output 'Session cookies after login:'
$session.Cookies.GetCookies($base) | ForEach-Object { Write-Output ("{0}={1}" -f $_.Name,$_.Value) }

# Get csrftoken cookie from session
$cookie = $session.Cookies.GetCookies($base) | Where-Object { $_.Name -eq 'csrftoken' } | Select-Object -First 1
if ($cookie) { $csrftoken = $cookie.Value; Write-Output "Got csrftoken cookie: $csrftoken" } else { Write-Output 'No csrftoken cookie found; attempting to use earlier token'; $csrftoken = $ct }

# Upload the model file
$modelPath = 'C:\Users\akhil\agri\agri\model_2feat.h5'
if (-not (Test-Path $modelPath)) { Write-Output "Model file not found at $modelPath"; exit 1 }
$form2 = @{ model = Get-Item $modelPath; feature_names = '["fertilizer_quantity","rainfall"]' }
$uploadHeaders = @{ 'X-CSRFToken' = $csrftoken; 'Referer' = "$base/admin/login/" }
Write-Output 'Uploading model via admin endpoint...'
try {
    $uploadResp = Invoke-WebRequest -Uri "$base/api/yield/upload_model/" -Method Post -Form $form2 -WebSession $session -Headers $uploadHeaders -UseBasicParsing
    Write-Output 'Upload response status:' $uploadResp.StatusCode
    Write-Output 'Upload response content:'
    Write-Output $uploadResp.Content
} catch {
    Write-Output 'Upload failed. Attempting to print response body if available.'
    if ($_.Exception.Response) {
        $respObj = $_.Exception.Response
        try {
            # For System.Net.Http.HttpResponseMessage
            $body = $respObj.Content.ReadAsStringAsync().Result
            Write-Output 'Response body (from HttpResponseMessage):'
            Write-Output $body
        } catch {
            try {
                $reader = New-Object System.IO.StreamReader($respObj.GetResponseStream())
                $body = $reader.ReadToEnd()
                Write-Output 'Response body (from WebException):'
                Write-Output $body
            } catch {
                Write-Output 'Could not read response body.'
            }
        }
    }
    Write-Output 'Upload exception:' $_.Exception.Message
    exit 1
}

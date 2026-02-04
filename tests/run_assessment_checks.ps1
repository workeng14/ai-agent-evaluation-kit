$baseUrl = "http://127.0.0.1:8000"
$passed = 0
$failed = 0

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Assessment Checks" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "[1] Checking /health endpoint..." -ForegroundColor Yellow
try {
    $health = Invoke-RestMethod -Uri "$baseUrl/health" -Method Get
    if ($health.status -eq "ok") {
        Write-Host "  PASS: Health check OK" -ForegroundColor Green
        Write-Host "    DB exists: $($health.db_exists)" -ForegroundColor Gray
        Write-Host "    Chunks loaded: $($health.chunks_loaded)" -ForegroundColor Gray
        $passed++
    } else {
        Write-Host "  FAIL: Health check failed" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  FAIL: Cannot connect to server" -ForegroundColor Red
    Write-Host "    Error: $_" -ForegroundColor Red
    $failed++
}

Write-Host ""

Write-Host "[2] SQL: Count rows in stock_prices..." -ForegroundColor Yellow
try {
    $body = @{ query = "Using ONLY the stock_prices database, how many rows are in stock_prices? Include the SQL query used."; disable_cache = $true } | ConvertTo-Json
    $response = Invoke-RestMethod -Uri "$baseUrl/query" -Method Post -ContentType "application/json" -Body $body
    
    if ($response.route -eq "SQL_ONLY" -and $response.sql_valid -eq $true -and $response.answer -match "\d+") {
        Write-Host "  PASS: Row count query" -ForegroundColor Green
        $passed++
    } else {
        Write-Host "  FAIL: Row count query" -ForegroundColor Red
        Write-Host "    Route: $($response.route), SQL valid: $($response.sql_valid)" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  FAIL: Query failed - $_" -ForegroundColor Red
    $failed++
}

Write-Host "[3] SQL: Highest TSLA close in 2023..." -ForegroundColor Yellow
try {
    $body = @{ query = "Using ONLY the stock_prices database, what was the highest TSLA close in 2023? Include the SQL query used."; disable_cache = $true } | ConvertTo-Json
    $response = Invoke-RestMethod -Uri "$baseUrl/query" -Method Post -ContentType "application/json" -Body $body
    
    if ($response.route -eq "SQL_ONLY" -and $response.sql_valid -eq $true -and $response.sql_query -match "MAX\(close\)" -and $response.sql_query -match "TSLA") {
        Write-Host "  PASS: Highest TSLA close query" -ForegroundColor Green
        $passed++
    } else {
        Write-Host "  FAIL: Highest TSLA close query" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  FAIL: Query failed - $_" -ForegroundColor Red
    $failed++
}

Write-Host "[4] SQL: TSLA close > open on 2023-06-01..." -ForegroundColor Yellow
try {
    $body = @{ query = "Using ONLY the stock_prices database, on 2023-06-01 was TSLA close greater than open? Answer Yes/No and include the SQL query used."; disable_cache = $true } | ConvertTo-Json
    $response = Invoke-RestMethod -Uri "$baseUrl/query" -Method Post -ContentType "application/json" -Body $body
    
    if ($response.route -eq "SQL_ONLY" -and $response.sql_valid -eq $true -and ($response.answer -match "Yes" -or $response.answer -match "No")) {
        Write-Host "  PASS: Yes/No query" -ForegroundColor Green
        $passed++
    } else {
        Write-Host "  FAIL: Yes/No query" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  FAIL: Query failed - $_" -ForegroundColor Red
    $failed++
}

Write-Host "[5] SQL: List tables..." -ForegroundColor Yellow
try {
    $body = @{ query = "Using ONLY the stock_prices database, list all tables."; disable_cache = $true } | ConvertTo-Json
    $response = Invoke-RestMethod -Uri "$baseUrl/query" -Method Post -ContentType "application/json" -Body $body
    
    if ($response.route -eq "SQL_ONLY" -and $response.answer -match "stock_prices") {
        Write-Host "  PASS: List tables query" -ForegroundColor Green
        $passed++
    } else {
        Write-Host "  FAIL: List tables query" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  FAIL: Query failed - $_" -ForegroundColor Red
    $failed++
}

Write-Host "[6] SQL: TSLA row count for 2023..." -ForegroundColor Yellow
try {
    $body = @{ query = "Using ONLY the stock_prices database, how many TSLA rows are there for 2023?"; disable_cache = $true } | ConvertTo-Json
    $response = Invoke-RestMethod -Uri "$baseUrl/query" -Method Post -ContentType "application/json" -Body $body
    
    if ($response.route -eq "SQL_ONLY" -and $response.sql_valid -eq $true) {
        Write-Host "  PASS: TSLA row count 2023 query" -ForegroundColor Green
        $passed++
    } else {
        Write-Host "  FAIL: TSLA row count 2023 query" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  FAIL: Query failed - $_" -ForegroundColor Red
    $failed++
}

Write-Host "[7] PDF: Apple's net sales in 2023..." -ForegroundColor Yellow
try {
    $body = @{ query = "What were Apple's net sales in 2023? Answer using the 10-K only."; disable_cache = $true } | ConvertTo-Json
    $response = Invoke-RestMethod -Uri "$baseUrl/query" -Method Post -ContentType "application/json" -Body $body
    
    if ($response.route -eq "PDF_ONLY" -and ($response.sql_query -eq $null -or $response.sql_query -eq "")) {
        if ($health.chunks_loaded -eq 0) {
            if ($response.answer -match "PDF retrieval failed" -or $response.answer -match "No relevant documents") {
                Write-Host "  PASS: PDF query (expected failure, chunks_loaded=0)" -ForegroundColor Green
                $passed++
            } else {
                Write-Host "  FAIL: Should return retrieval error when chunks_loaded=0" -ForegroundColor Red
                $failed++
            }
        } else {
            if ($response.sources.Count -gt 0) {
                Write-Host "  PASS: PDF query (with sources)" -ForegroundColor Green
                $passed++
            } else {
                Write-Host "  FAIL: Should have sources when chunks_loaded > 0" -ForegroundColor Red
                $failed++
            }
        }
    } else {
        Write-Host "  FAIL: PDF query routing" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  FAIL: Query failed - $_" -ForegroundColor Red
    $failed++
}

Write-Host "[8] PDF: Microsoft's operating income in 2023..." -ForegroundColor Yellow
try {
    $body = @{ query = "What was Microsoft's operating income in 2023? Use the 10-K only."; disable_cache = $true } | ConvertTo-Json
    $response = Invoke-RestMethod -Uri "$baseUrl/query" -Method Post -ContentType "application/json" -Body $body
    
    if ($response.route -eq "PDF_ONLY" -and ($response.sql_query -eq $null -or $response.sql_query -eq "")) {
        Write-Host "  PASS: PDF query (Microsoft)" -ForegroundColor Green
        $passed++
    } else {
        Write-Host "  FAIL: PDF query routing" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  FAIL: Query failed - $_" -ForegroundColor Red
    $failed++
}

Write-Host "[9] PDF: Apple net sales by category..." -ForegroundColor Yellow
try {
    $body = @{ query = "From Apple's 2023 10-K, what are Net Sales by Category for Products and Services?"; disable_cache = $true } | ConvertTo-Json
    $response = Invoke-RestMethod -Uri "$baseUrl/query" -Method Post -ContentType "application/json" -Body $body
    
    if ($response.route -eq "PDF_ONLY") {
        Write-Host "  PASS: PDF query (category)" -ForegroundColor Green
        $passed++
    } else {
        Write-Host "  FAIL: PDF query routing" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  FAIL: Query failed - $_" -ForegroundColor Red
    $failed++
}

Write-Host "[10] PDF: Apple operating margin calculation..." -ForegroundColor Yellow
try {
    $body = @{ query = "What was Apple's operating margin in 2023? Use the 10-K values and show the calculation."; disable_cache = $true } | ConvertTo-Json
    $response = Invoke-RestMethod -Uri "$baseUrl/query" -Method Post -ContentType "application/json" -Body $body
    
    if ($response.route -eq "PDF_ONLY") {
        Write-Host "  PASS: PDF query (operating margin)" -ForegroundColor Green
        $passed++
    } else {
        Write-Host "  FAIL: PDF query routing" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  FAIL: Query failed - $_" -ForegroundColor Red
    $failed++
}

Write-Host "[11] PDF: Arabic query..." -ForegroundColor Yellow
try {
    $bodyObj = @{ query = "ما هي أرباح Apple لعام 2023 حسب تقرير 10-K فقط؟"; disable_cache = $true }
    $bodyJson = $bodyObj | ConvertTo-Json -Compress
    $bodyBytes = [System.Text.Encoding]::UTF8.GetBytes($bodyJson)
    $response = Invoke-RestMethod -Uri "$baseUrl/query" -Method Post -ContentType "application/json; charset=utf-8" -Body $bodyBytes
    
    if ($response.route -eq "PDF_ONLY") {
        Write-Host "  PASS: PDF query (Arabic)" -ForegroundColor Green
        $passed++
    } else {
        Write-Host "  FAIL: PDF query routing" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  FAIL: Query failed - $_" -ForegroundColor Red
    $failed++
}

Write-Host "[12] API contract: query vs question fields..." -ForegroundColor Yellow
try {
    $queryText = "Using ONLY the stock_prices database, how many rows are in stock_prices?"
    $body1 = @{ query = $queryText; disable_cache = $true } | ConvertTo-Json
    $body2 = @{ question = $queryText; disable_cache = $true } | ConvertTo-Json
    
    $response1 = Invoke-RestMethod -Uri "$baseUrl/query" -Method Post -ContentType "application/json" -Body $body1
    $response2 = Invoke-RestMethod -Uri "$baseUrl/query" -Method Post -ContentType "application/json" -Body $body2
    
    if ($response1.route -eq $response2.route -and $response1.sql_valid -eq $response2.sql_valid) {
        Write-Host "  PASS: API contract (query vs question)" -ForegroundColor Green
        $passed++
    } else {
        Write-Host "  FAIL: API contract mismatch" -ForegroundColor Red
        $failed++
    }
} catch {
    Write-Host "  FAIL: API contract test failed - $_" -ForegroundColor Red
    $failed++
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Results: $passed passed, $failed failed" -ForegroundColor $(if ($failed -eq 0) { "Green" } else { "Red" })
Write-Host "========================================" -ForegroundColor Cyan

if ($failed -eq 0) {
    exit 0
} else {
    exit 1
}

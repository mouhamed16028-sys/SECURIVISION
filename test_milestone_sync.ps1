# Script de test pour la synchronisation Milestone

Write-Host "=== TEST DU WEBHOOK MILESTONE /api/milestone/cameras/sync/ ===" -ForegroundColor Green

# Attendre que le serveur soit prêt
Write-Host "Attente que le serveur soit prêt..."
Start-Sleep -Seconds 3

# Test 1 : Synchronisation avec plusieurs caméras
Write-Host "`nTest 1 : Synchronisation de caméras depuis Milestone" -ForegroundColor Yellow

$body = @{
    cameras = @(
        @{
            name = "Caméra Milestone 1"
            ip_address = "192.168.1.101"
            location = "Entrée Milestone"
            status = "active"
        },
        @{
            name = "Caméra Milestone 2"
            ip_address = "192.168.1.102"
            location = "Parking Milestone"
            status = "active"
        },
        @{
            name = "Caméra Milestone 3"
            ip_address = "192.168.1.103"
            location = "Couloir Milestone"
            status = "inactive"
        }
    )
} | ConvertTo-Json -Depth 10

try {
    $response = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/milestone/cameras/sync/" -Method POST -Headers @{"Content-Type"="application/json"} -Body $body
    Write-Host "SUCCÈS !" -ForegroundColor Green
    Write-Host "Réponse: "
    $response | ConvertTo-Json -Depth 5
} catch {
    Write-Host "ERREUR : $($_.Exception.Message)" -ForegroundColor Red
    if ($_.ErrorDetails) {
        Write-Host "Détails: $($_.ErrorDetails.Message)" -ForegroundColor Red
    }
}

Start-Sleep -Seconds 2

# Test 2 : Test avec format invalide
Write-Host "`nTest 2 : Test avec format invalide (devrait échouer)" -ForegroundColor Yellow
$invalidBody = '{"test": "data"}'
try {
    $response = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/milestone/cameras/sync/" -Method POST -Headers @{"Content-Type"="application/json"} -Body $invalidBody
    Write-Host "Réponse: " -NoNewline
    $response | ConvertTo-Json
} catch {
    Write-Host "ERREUR attendue: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host "`n=== TESTS TERMINÉS ===" -ForegroundColor Green
Write-Host "Consultez la console Django pour voir les logs détaillés"


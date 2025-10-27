# Script de test pour le webhook IA

Write-Host "=== TEST DU WEBHOOK /api/ia/detections/ ===" -ForegroundColor Green

# Attendre que le serveur soit prêt
Start-Sleep -Seconds 3

# Test 1 : Détection normale avec confiance élevée
Write-Host "`nTest 1 : Détection intrusion avec confiance élevée" -ForegroundColor Yellow
$body = '{"camera_id": 1, "detection_type": "intrusion", "confidence": 0.95, "description": "Test détection intrusion", "timestamp": "2024-01-15T14:30:00Z"}'
try {
    $response = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/ia/detections/" -Method POST -Headers @{"Content-Type"="application/json"} -Body $body
    Write-Host "SUCCÈS !" -ForegroundColor Green
    Write-Host "Réponse: " -NoNewline
    $response | ConvertTo-Json
} catch {
    Write-Host "ERREUR : $($_.Exception.Message)" -ForegroundColor Red
}

Start-Sleep -Seconds 2

# Test 2 : Détection avec confiance moyenne
Write-Host "`nTest 2 : Détection mouvement avec confiance moyenne" -ForegroundColor Yellow
$body = '{"camera_id": 2, "detection_type": "motion", "confidence": 0.75, "description": "Test détection mouvement", "timestamp": "2024-01-15T14:35:00Z"}'
try {
    $response = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/ia/detections/" -Method POST -Headers @{"Content-Type"="application/json"} -Body $body
    Write-Host "SUCCÈS !" -ForegroundColor Green
    Write-Host "Réponse: " -NoNewline
    $response | ConvertTo-Json
} catch {
    Write-Host "ERREUR : $($_.Exception.Message)" -ForegroundColor Red
}

Start-Sleep -Seconds 2

# Test 3 : Test avec champs manquants
Write-Host "`nTest 3 : Test avec champs manquants (devrait échouer)" -ForegroundColor Yellow
$body = '{"camera_id": 1, "detection_type": "intrusion"}'
try {
    $response = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/ia/detections/" -Method POST -Headers @{"Content-Type"="application/json"} -Body $body
    Write-Host "Réponse: " -NoNewline
    $response | ConvertTo-Json
} catch {
    Write-Host "ERREUR attendue: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host "`n=== TESTS TERMINÉS ===" -ForegroundColor Green
Write-Host "Consultez la console Django pour voir les logs détaillés"


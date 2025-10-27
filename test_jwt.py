"""
Script de test pour l'authentification JWT
Utilisation: python test_jwt.py
"""
import requests
import json

BASE_URL = 'http://localhost:8000'

print("🧪 Test de l'authentification JWT\n")

# Test 1: Obtenir un token
print("1️⃣ Test d'obtention d'un token...")
try:
    response = requests.post(
        f'{BASE_URL}/api/auth/token/',
        json={'username': 'admin', 'password': 'admin'},
        timeout=5
    )
    
    if response.status_code == 200:
        tokens = response.json()
        print("✅ Token obtenu avec succès!")
        print(f"   Access Token: {tokens['access'][:50]}...")
        print(f"   Refresh Token: {tokens['refresh'][:50]}...\n")
        
        access_token = tokens['access']
        
        # Test 2: Utiliser le token
        print("2️⃣ Test d'utilisation du token...")
        headers = {'Authorization': f'Bearer {access_token}'}
        response = requests.get(f'{BASE_URL}/api/cameras/', headers=headers, timeout=5)
        
        if response.status_code == 200:
            print("✅ Accès autorisé! API protégée fonctionne.")
            data = response.json()
            print(f"   Nombre de caméras: {data.get('count', 0)}\n")
        else:
            print(f"❌ Erreur: {response.status_code}")
            print(f"   Réponse: {response.text}\n")
        
        # Test 3: Rafraîchir le token
        print("3️⃣ Test de rafraîchissement du token...")
        response = requests.post(
            f'{BASE_URL}/api/auth/token/refresh/',
            json={'refresh': tokens['refresh']},
            timeout=5
        )
        
        if response.status_code == 200:
            new_token = response.json()['access']
            print("✅ Token rafraîchi avec succès!")
            print(f"   Nouveau Access Token: {new_token[:50]}...\n")
        else:
            print(f"❌ Erreur: {response.status_code}\n")
    
    else:
        print(f"❌ Erreur lors de l'obtention du token: {response.status_code}")
        print(f"   Réponse: {response.text}\n")
        print("💡 Astuce: Créez un superutilisateur avec:")
        print("   python manage.py createsuperuser\n")

except requests.exceptions.ConnectionError:
    print("❌ Impossible de se connecter au serveur.")
    print("   Assurez-vous que le serveur Django est démarré:")
    print("   python manage.py runserver\n")
except Exception as e:
    print(f"❌ Erreur: {e}\n")

# Test 4: Vérifier que les webhooks sont publics
print("4️⃣ Test d'accès public aux webhooks...")
try:
    # Test avec des données fictives
    test_data = {
        'camera_id': 1,
        'detection_type': 'motion',
        'confidence': 0.95,
        'description': 'Test webhook'
    }
    
    response = requests.post(
        f'{BASE_URL}/api/ia/detections/',
        json=test_data,
        timeout=5
    )
    
    # On s'attend à un 404 (caméra inexistante) ou 201, mais pas un 401 (non autorisé)
    if response.status_code == 401:
        print("❌ Le webhook nécessite une authentification (ne devrait pas!)")
    elif response.status_code in [201, 400, 404]:
        print("✅ Webhook accessible publiquement (401 attendu si non authentifié)")
    else:
        print(f"⚠️ Status code: {response.status_code}")
        
except Exception as e:
    print(f"⚠️ Erreur: {e}")

print("\n✅ Tests terminés!")


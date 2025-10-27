import os
import sys
import requests

BASE_URL = 'http://127.0.0.1:8000'

# Credentials: prefer CLI args, then env vars, then defaults
# Usage: python test_auth.py <username> <password>
if len(sys.argv) >= 3:
    USERNAME = sys.argv[1]
    PASSWORD = sys.argv[2]
else:
    USERNAME = os.getenv('JWT_USER', 'admin')
    PASSWORD = os.getenv('JWT_PASS', '1234')


def safe_print(label: str, value: str) -> None:
    try:
        print(label, value)
    except UnicodeEncodeError:
        # Replace non-encodable chars
        print(label, value.encode('ascii', 'replace').decode('ascii'))


def main() -> int:
    print('=== TEST AUTHENTIFICATION JWT ===')

    # 1) Obtain token
    print('\n1) Obtention du token...')
    try:
        token_resp = requests.post(
            f'{BASE_URL}/api/auth/token/',
            json={'username': USERNAME, 'password': PASSWORD},
            timeout=10,
        )
    except Exception as e:
        safe_print('Erreur de connexion:', str(e))
        return 1

    print('Status:', token_resp.status_code)
    if token_resp.status_code != 200:
        print("Echec d'obtention du token")
        safe_print('Reponse:', token_resp.text)
        print("Astuce: verifiez les identifiants ou creez un utilisateur avec 'python manage.py createsuperuser'")
        return 1

    tokens = token_resp.json()
    access = tokens.get('access')
    refresh = tokens.get('refresh')
    safe_print('Access Token:', (access[:50] + '...') if access else '-')
    safe_print('Refresh Token:', (refresh[:50] + '...') if refresh else '-')

    # 2) Call protected endpoint
    print('\n2) Appel de /api/cameras/ avec le token...')
    headers = {'Authorization': f'Bearer {access}'}
    api_resp = requests.get(f'{BASE_URL}/api/cameras/', headers=headers, timeout=10)
    print('Status:', api_resp.status_code)
    if api_resp.status_code == 200:
        try:
            data = api_resp.json()
            count = data.get('count', None)
            if count is not None:
                print('Succes: pagination detectee, count =', count)
            else:
                if isinstance(data, list):
                    print('Succes: liste detectee, taille =', len(data))
                else:
                    print('Succes: reponse OK')
        except Exception:
            print('Succes: reponse OK (non-json)')
    else:
        print('Echec: acces refuse')
        safe_print('Reponse:', api_resp.text)
        return 1

    # 3) Refresh token
    print('\n3) Rafraichissement du token...')
    refresh_resp = requests.post(
        f'{BASE_URL}/api/auth/token/refresh/',
        json={'refresh': refresh},
        timeout=10,
    )
    print('Status:', refresh_resp.status_code)
    if refresh_resp.status_code == 200:
        new_access = refresh_resp.json().get('access')
        safe_print('Nouveau access token:', (new_access[:50] + '...') if new_access else '-')
    else:
        safe_print('Echec du rafraichissement:', refresh_resp.text)

    print('\nTest termine')
    return 0


if __name__ == '__main__':
    sys.exit(main())

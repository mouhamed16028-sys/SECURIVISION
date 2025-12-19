"""
Script de scan réseau pour détecter et intégrer automatiquement la caméra EcamX
dans SECURIVISION.

Usage:
    python manage.py shell < scripts/scan_ecamx_camera.py
    OU
    python scripts/scan_ecamx_camera.py (si exécuté depuis le répertoire du projet)
"""

import socket
import requests
import concurrent.futures
import time
import sys
import os
from datetime import datetime

# Configuration Django
if __name__ == "__main__":
    # Ajouter le chemin du projet au PYTHONPATH
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, project_root)
    
    # Configuration Django
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    import django
    django.setup()

from api.models import Camera

# ============================================================================
# CONFIGURATION
# ============================================================================

# Réseau à scanner (10.25.16.xxx)
NETWORK_BASE = "10.25.16"
NETWORK_RANGE = range(1, 255)  # 10.25.16.1 à 10.25.16.254

# Ports communs des caméras IP
CAMERA_PORTS = [80, 443, 554, 8000, 8080, 37777, 8554, 1935]

# Timeout pour les connexions (en secondes)
CONNECTION_TIMEOUT = 1.5
HTTP_TIMEOUT = 2

# URLs communes des caméras pour test HTTP
CAMERA_URLS = [
    "/",
    "/video",
    "/stream",
    "/cgi-bin",
    "/web",
    "/index.html",
    "/live",
    "/mjpeg",
    "/snapshot.cgi",
    "/videostream.cgi"
]

# Mots-clés pour identifier EcamX / EasyCamera
ECAMX_KEYWORDS = [
    "ecamx",
    "ecam",
    "easycamera",
    "easy camera",
    "ip camera",
    "network camera",
    "surveillance",
    "camera",
    "webcam",
    "onvif",
    "rtsp"
]

# ============================================================================
# FONCTIONS DE SCAN RÉSEAU
# ============================================================================

def scan_port(ip, port, timeout=CONNECTION_TIMEOUT):
    """
    Teste si un port est ouvert sur une IP donnée.
    
    Args:
        ip: Adresse IP à tester
        port: Port à tester
        timeout: Timeout de connexion
    
    Returns:
        True si le port est ouvert, False sinon
    """
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
    except Exception as e:
        return False

def scan_ports_for_ip(ip, ports=CAMERA_PORTS):
    """
    Scanne plusieurs ports pour une IP donnée.
    
    Args:
        ip: Adresse IP à scanner
        ports: Liste des ports à tester
    
    Returns:
        Liste des ports ouverts
    """
    open_ports = []
    for port in ports:
        if scan_port(ip, port):
            open_ports.append(port)
            print(f"  [OK] Port {port} ouvert sur {ip}")
    return open_ports

def test_http_connection(ip, port=80, timeout=HTTP_TIMEOUT):
    """
    Teste une connexion HTTP sur une IP et port donnés.
    
    Args:
        ip: Adresse IP
        port: Port HTTP
        timeout: Timeout de la requête
    
    Returns:
        Tuple (success, response, headers) ou (False, None, None)
    """
    try:
        url = f"http://{ip}:{port}"
        response = requests.get(url, timeout=timeout, allow_redirects=True)
        headers = dict(response.headers)
        return True, response, headers
    except requests.exceptions.RequestException:
        try:
            url = f"https://{ip}:{port}"
            response = requests.get(url, timeout=timeout, verify=False, allow_redirects=True)
            headers = dict(response.headers)
            return True, response, headers
        except:
            return False, None, None
    except Exception as e:
        return False, None, None

def test_camera_urls(ip, port=80, urls=CAMERA_URLS):
    """
    Teste plusieurs URLs communes des caméras.
    
    Args:
        ip: Adresse IP
        port: Port HTTP
        urls: Liste des URLs à tester
    
    Returns:
        Liste des URLs qui répondent
    """
    responding_urls = []
    for url_path in urls:
        try:
            full_url = f"http://{ip}:{port}{url_path}"
            response = requests.get(full_url, timeout=1, allow_redirects=False)
            if response.status_code in [200, 301, 302, 401, 403]:
                responding_urls.append(url_path)
        except:
            continue
    return responding_urls

def identify_camera_type(ip, port=80, headers=None, response_text=None):
    """
    Identifie le type de caméra via les headers HTTP et le contenu.
    
    Args:
        ip: Adresse IP
        port: Port HTTP
        headers: Headers HTTP (optionnel)
        response_text: Contenu de la réponse (optionnel)
    
    Returns:
        Dict avec les informations détectées
    """
    info = {
        "is_camera": False,
        "manufacturer": None,
        "model": None,
        "camera_type": None,
        "confidence": 0
    }
    
    # Si pas de headers, faire une requête HTTP
    if headers is None:
        success, response, headers = test_http_connection(ip, port)
        if not success:
            return info
        response_text = response.text if response else ""
    
    headers_lower = {k.lower(): v.lower() for k, v in headers.items()}
    text_lower = (response_text or "").lower()
    
    # Vérifier les headers pour des indices de caméra
    server_header = headers_lower.get('server', '')
    www_authenticate = headers_lower.get('www-authenticate', '')
    content_type = headers_lower.get('content-type', '')
    
    # Détection EcamX / EasyCamera spécifique
    if any(keyword in text_lower or keyword in server_header for keyword in ['ecamx', 'ecam', 'easycamera', 'easy camera']):
        info["is_camera"] = True
        info["manufacturer"] = "EcamX (EasyCamera)"
        info["camera_type"] = "physical"
        info["confidence"] = 95
        return info
    
    # Détection générique de caméra IP
    camera_indicators = [
        'camera' in server_header,
        'ipcam' in server_header,
        'webcam' in server_header,
        'onvif' in text_lower,
        'rtsp' in text_lower,
        'mjpeg' in text_lower,
        'videostream' in text_lower,
        'snapshot' in text_lower,
        'camera' in text_lower[:500],  # Premiers 500 caractères
    ]
    
    if any(camera_indicators):
        info["is_camera"] = True
        info["camera_type"] = "physical"
        info["confidence"] = 70
        
        # Essayer d'identifier le fabricant
        if 'hikvision' in text_lower or 'hikvision' in server_header:
            info["manufacturer"] = "Hikvision"
        elif 'dahua' in text_lower or 'dahua' in server_header:
            info["manufacturer"] = "Dahua"
        elif 'axis' in text_lower or 'axis' in server_header:
            info["manufacturer"] = "Axis"
        elif 'tp-link' in text_lower or 'tp-link' in server_header:
            info["manufacturer"] = "TP-Link"
        else:
            info["manufacturer"] = "Unknown"
    
    return info

def test_rtsp_connection(ip, port=554):
    """
    Teste une connexion RTSP (Streaming vidéo).
    
    Args:
        ip: Adresse IP
        port: Port RTSP (défaut 554)
    
    Returns:
        True si RTSP répond, False sinon
    """
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex((ip, port))
        sock.close()
        if result == 0:
            # Essayer une requête RTSP basique
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(1)
                sock.connect((ip, port))
                sock.send(b"OPTIONS rtsp://" + ip.encode() + b" RTSP/1.0\r\n\r\n")
                response = sock.recv(1024)
                sock.close()
                return b"RTSP" in response or b"200" in response
            except:
                return True  # Le port est ouvert, probablement RTSP
        return False
    except:
        return False

def scan_ip_for_camera(ip):
    """
    Scanne une IP complète pour détecter si c'est une caméra.
    
    Args:
        ip: Adresse IP à scanner
    
    Returns:
        Dict avec les informations de la caméra ou None
    """
    print(f"\n[SCAN] Analyse de {ip}...")
    
    # 1. Scanner les ports
    open_ports = scan_ports_for_ip(ip)
    
    if not open_ports:
        print(f"  [X] Aucun port ouvert sur {ip}")
        return None
    
    print(f"  [OK] {len(open_ports)} port(s) ouvert(s): {open_ports}")
    
    # 2. Tester HTTP sur les ports ouverts
    camera_info = {
        "ip": ip,
        "open_ports": open_ports,
        "http_port": None,
        "rtsp_port": None,
        "http_responding": False,
        "rtsp_responding": False,
        "camera_type_info": {},
        "responding_urls": []
    }
    
    # Trouver le port HTTP (80, 443, 8080, 8000)
    http_ports = [p for p in open_ports if p in [80, 443, 8080, 8000]]
    
    if http_ports:
        for port in http_ports:
            print(f"  [HTTP] Test sur port {port}...")
            success, response, headers = test_http_connection(ip, port)
            if success:
                camera_info["http_port"] = port
                camera_info["http_responding"] = True
                print(f"    [OK] HTTP répond sur port {port}")
                
                # Identifier le type de caméra
                response_text = response.text if response else ""
                camera_type_info = identify_camera_type(ip, port, headers, response_text)
                camera_info["camera_type_info"] = camera_type_info
                
                if camera_type_info["is_camera"]:
                    print(f"    [OK] Camera detectee! Type: {camera_type_info.get('manufacturer', 'Unknown')}")
                    print(f"      Confiance: {camera_type_info.get('confidence', 0)}%")
                
                # Tester les URLs communes
                responding_urls = test_camera_urls(ip, port)
                camera_info["responding_urls"] = responding_urls
                if responding_urls:
                    print(f"    [OK] URLs repondantes: {', '.join(responding_urls[:3])}")
                
                break
    
    # 3. Tester RTSP (port 554)
    if 554 in open_ports:
        print(f"  [RTSP] Test sur port 554...")
        if test_rtsp_connection(ip, 554):
            camera_info["rtsp_port"] = 554
            camera_info["rtsp_responding"] = True
            print(f"    [OK] RTSP repond sur port 554")
    
    # 4. Déterminer si c'est une caméra
    is_camera = (
        camera_info["camera_type_info"].get("is_camera", False) or
        camera_info["rtsp_responding"] or
        (camera_info["http_responding"] and len(camera_info["responding_urls"]) > 0)
    )
    
    if is_camera:
        camera_info["is_camera"] = True
        return camera_info
    else:
        print(f"  [X] {ip} ne semble pas etre une camera")
        return None

# ============================================================================
# FONCTION DE SCAN RÉSEAU COMPLET
# ============================================================================

def scan_network(network_base=NETWORK_BASE, network_range=NETWORK_RANGE, max_workers=20):
    """
    Scanne un réseau complet pour trouver des caméras.
    
    Args:
        network_base: Base du réseau (ex: "10.25.16")
        network_range: Range d'IPs à scanner
        max_workers: Nombre de threads parallèles
    
    Returns:
        Liste des caméras détectées
    """
    print(f"\n{'='*70}")
    print(f"SCAN RÉSEAU: {network_base}.x")
    print(f"{'='*70}\n")
    
    cameras_found = []
    ip_list = [f"{network_base}.{i}" for i in network_range]
    
    # Scanner avec threads parallèles
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_ip = {executor.submit(scan_ip_for_camera, ip): ip for ip in ip_list}
        
        for future in concurrent.futures.as_completed(future_to_ip):
            ip = future_to_ip[future]
            try:
                result = future.result()
                if result and result.get("is_camera"):
                    cameras_found.append(result)
            except Exception as e:
                print(f"  ✗ Erreur lors du scan de {ip}: {e}")
    
    return cameras_found

# ============================================================================
# INTÉGRATION DJANGO
# ============================================================================

def integrate_camera_to_django(camera_info, location="Zone Principale", auto_confirm=True):
    """
    Intègre une caméra détectée dans la base de données Django.
    
    Args:
        camera_info: Dict avec les informations de la caméra
        location: Localisation de la caméra
        auto_confirm: Si True, crée automatiquement sans confirmation
    
    Returns:
        Instance Camera créée ou None
    """
    ip = camera_info["ip"]
    
    # Vérifier si la caméra existe déjà
    existing = Camera.objects.filter(ip_address=ip).first()
    if existing:
        print(f"\n[!] Camera avec IP {ip} existe deja: {existing.name}")
        if not auto_confirm:
            response = input("Mettre à jour? (o/n): ")
            if response.lower() != 'o':
                return existing
        existing.status = 'active'
        existing.save()
        print(f"[OK] Camera mise a jour: {existing}")
        return existing
    
    # Générer un nom pour la caméra
    manufacturer = camera_info["camera_type_info"].get("manufacturer", "Unknown")
    ip_suffix = ip.split('.')[-1]
    
    if "EcamX" in manufacturer or "EasyCamera" in manufacturer:
        camera_name = f"EasyCamera {ip_suffix}"
    elif manufacturer != "Unknown":
        camera_name = f"{manufacturer} {ip_suffix}"
    else:
        camera_name = f"Camera {ip_suffix}"
    
    # Générer l'URL de stream RTSP si disponible
    stream_url = ""
    if camera_info.get("rtsp_responding"):
        rtsp_port = camera_info.get("rtsp_port", 554)
        # Format RTSP standard (peut nécessiter authentification)
        stream_url = f"rtsp://{ip}:{rtsp_port}/stream"
    
    # Créer la caméra
    camera = Camera.objects.create(
        name=camera_name,
        ip_address=ip,
        location=location,
        status='active'
    )
    
    print(f"\n{'='*70}")
    print(f"[OK] CAMERA INTEGREE DANS SECURIVISION")
    print(f"{'='*70}")
    print(f"Nom: {camera.name}")
    print(f"IP: {camera.ip_address}")
    print(f"Localisation: {camera.location}")
    print(f"Statut: {camera.status}")
    if stream_url:
        print(f"Stream URL: {stream_url}")
    print(f"{'='*70}\n")
    
    return camera

# ============================================================================
# FONCTION PRINCIPALE
# ============================================================================

def main():
    """
    Fonction principale du script.
    """
    print("\n" + "="*70)
    print("SCAN ECAMX - DÉTECTION ET INTÉGRATION CAMÉRA")
    print("="*70)
    print(f"Démarrage: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Réseau cible: {NETWORK_BASE}.x")
    print(f"Ports à scanner: {', '.join(map(str, CAMERA_PORTS))}")
    print("="*70)
    
    start_time = time.time()
    
    # Scanner le réseau
    cameras_found = scan_network()
    
    scan_duration = time.time() - start_time
    
    # Afficher les résultats
    print(f"\n{'='*70}")
    print(f"RÉSULTATS DU SCAN")
    print(f"{'='*70}")
    print(f"Durée: {scan_duration:.2f} secondes")
    print(f"Caméras trouvées: {len(cameras_found)}")
    print(f"{'='*70}\n")
    
    if not cameras_found:
        print("[X] Aucune camera detectee sur le reseau.")
        print("\nVérifications à faire:")
        print("  - La caméra est-elle allumée et connectée au réseau?")
        print("  - Le réseau est-il correct? (10.25.16.xxx)")
        print("  - Les ports de la caméra sont-ils ouverts?")
        return
    
    # Afficher les caméras trouvées
    for idx, cam_info in enumerate(cameras_found, 1):
        print(f"\n[Caméra #{idx}]")
        print(f"  IP: {cam_info['ip']}")
        print(f"  Ports ouverts: {cam_info['open_ports']}")
        if cam_info.get('http_port'):
            print(f"  HTTP: Port {cam_info['http_port']}")
        if cam_info.get('rtsp_port'):
            print(f"  RTSP: Port {cam_info['rtsp_port']}")
        cam_type = cam_info.get('camera_type_info', {})
        if cam_type.get('manufacturer'):
            print(f"  Fabricant: {cam_type['manufacturer']}")
        print(f"  Confiance: {cam_type.get('confidence', 0)}%")
    
    # Intégrer les caméras dans Django
    print(f"\n{'='*70}")
    print("INTÉGRATION DANS SECURIVISION")
    print(f"{'='*70}\n")
    
    for cam_info in cameras_found:
        # Prioriser les caméras avec haute confiance ou EcamX/EasyCamera
        cam_type = cam_info.get('camera_type_info', {})
        manufacturer = str(cam_type.get('manufacturer', ''))
        if 'EcamX' in manufacturer or 'EasyCamera' in manufacturer or cam_type.get('confidence', 0) >= 70:
            location = input(f"\nLocalisation pour {cam_info['ip']} (défaut: 'Zone Principale'): ").strip()
            if not location:
                location = "Zone Principale"
            
            camera = integrate_camera_to_django(cam_info, location, auto_confirm=True)
            if camera:
                print(f"\n✅ Caméra {camera.name} intégrée avec succès!")
                print(f"   Accédez au dashboard: http://127.0.0.1:8000/dashboard/cameras/")
        else:
            print(f"\n⚠ Caméra {cam_info['ip']} détectée mais confiance faible ({cam_type.get('confidence', 0)}%)")
            response = input("Intégrer quand même? (o/n): ")
            if response.lower() == 'o':
                location = input(f"Localisation (défaut: 'Zone Principale'): ").strip()
                if not location:
                    location = "Zone Principale"
                camera = integrate_camera_to_django(cam_info, location, auto_confirm=True)
    
    print(f"\n{'='*70}")
    print("SCAN TERMINÉ")
    print(f"{'='*70}\n")

if __name__ == "__main__":
    main()


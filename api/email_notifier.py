import logging
import threading
from django.core.mail import EmailMessage
from django.conf import settings
from .models import SystemConfig, SystemSettings, Incident, IncidentCapture
import os
from PIL import Image
import io
import base64

logger = logging.getLogger(__name__)

def send_incident_email_with_captures(incident):
    """
    Envoie un email avec les captures en pièces jointes
    """
    try:
        # 1. Vérifier si les notifications email sont activées
        # Priorité: SystemConfig.notifications_email > SystemSettings.email_notifications_enabled
        
        # Vérifier d'abord SystemConfig (nouveau système utilisé par le dashboard)
        notifications_email_config = SystemConfig.get_config('notifications_email', None)
        
        if notifications_email_config is not None:
            # La valeur existe dans SystemConfig, l'utiliser
            if notifications_email_config is False:
                logger.info("📧 Notifications email désactivées dans SystemConfig (notifications_email=False)")
                return False
            else:
                logger.debug("📧 Notifications email activées dans SystemConfig")
        else:
            # SystemConfig n'a pas la valeur, vérifier SystemSettings (ancien système)
            try:
                settings_obj = SystemSettings.get_settings()
                if not settings_obj.email_notifications_enabled:
                    logger.info("📧 Notifications email désactivées dans SystemSettings")
                    return False
                else:
                    logger.debug("📧 Notifications email activées dans SystemSettings")
            except Exception as e:
                logger.warning(f"Erreur lecture SystemSettings: {e}, utilisation valeur par défaut (activé)")
                # Par défaut, activer les notifications si aucun système n'est configuré
        
        # 2. Préparer les destinataires
        # Essayer d'abord SystemSettings (ancien système)
        recipients = []
        try:
            settings_obj = SystemSettings.get_settings()
            if settings_obj.email_recipients:
                recipients = [email.strip() for email in settings_obj.email_recipients.split(',')]
                recipients = [email for email in recipients if email]  # Enlever les vides
        except:
            pass
        
        # Si pas de destinataires, utiliser l'email par défaut
        if not recipients:
            recipients = ['Mouhamed.Diop@emines.um6p.ma']
            logger.info("Utilisation email par défaut: Mouhamed.Diop@emines.um6p.ma")
        
        # 3. Récupérer les captures de l'incident
        captures = IncidentCapture.objects.filter(incident=incident).order_by('sequence_number')
        captures_count = captures.count()
        
        # 4. Préparer les pièces jointes
        attachments = []
        if captures_count > 0:
            for capture in captures:
                try:
                    # Les captures utilisent image_data (base64) au lieu d'un fichier image
                    if capture.image_data:
                        # Décoder l'image base64
                        try:
                            image_bytes = base64.b64decode(capture.image_data)
                        except Exception as e:
                            logger.warning(f"Erreur décodage base64 capture {capture.id}: {str(e)}")
                            continue
                        
                        # Ouvrir et optimiser l'image
                        with Image.open(io.BytesIO(image_bytes)) as img:
                            # Convertir en RGB si nécessaire
                            if img.mode in ('RGBA', 'LA', 'P'):
                                img = img.convert('RGB')
                            
                            # Redimensionner si trop grand (max 800x600)
                            max_size = (800, 600)
                            if img.width > max_size[0] or img.height > max_size[1]:
                                img.thumbnail(max_size, Image.Resampling.LANCZOS)
                            
                            # Sauvegarder dans buffer
                            img_buffer = io.BytesIO()
                            img.save(img_buffer, format='JPEG', quality=85, optimize=True)
                            img_bytes = img_buffer.getvalue()
                            
                            # Ajouter pièce jointe
                            filename = f"incident_{incident.id}_capture_{capture.sequence_number}.jpg"
                            attachments.append((filename, img_bytes, 'image/jpeg'))
                            logger.debug(f"Capture {capture.id} préparée: {len(img_bytes)} bytes")
                    else:
                        logger.warning(f"Capture {capture.id} n'a pas d'image_data")
                except Exception as e:
                    logger.error(f"Erreur préparation capture {capture.id}: {str(e)}")
                    continue
        
        # 5. Créer le contenu de l'email
        subject = f"[SECURIVISION] Incident #{incident.id} - {incident.get_incident_type_display()}"
        
        message_lines = [
            f"INCIDENT DETECTE - SECURIVISION",
            f"",
            f"ID Incident: {incident.id}",
            f"Référence: SEC-{incident.id:06d}",
            f"",
            f"Camera: {incident.camera.name}",
            f"Localisation: {incident.camera.location}",
            f"Heure détection: {incident.timestamp.strftime('%d/%m/%Y %H:%M:%S')}",
            f"Type: {incident.get_incident_type_display()}",
            f"Sévérité: {incident.severity.upper()}",
            f"",
            f"Description:",
            f"{incident.description}",
            f"",
        ]
        
        if captures_count > 0:
            message_lines.append(f"CAPTURES: {captures_count} image(s) jointe(s) à cet email")
            message_lines.append(f"")
            for i, capture in enumerate(captures, 1):
                message_lines.append(f"- Capture {i}: Séquence {capture.sequence_number}")
            message_lines.append(f"")
        else:
            message_lines.append(f"CAPTURES: Aucune capture disponible pour cet incident")
            message_lines.append(f"")
        
        message_lines.extend([
            f"---",
            f"SECURIVISION - Système de Surveillance Intelligente",
            f"Email envoyé automatiquement.",
            f"Ne pas répondre à cet email."
        ])
        
        message = "\n".join(message_lines)
        
        # 6. Envoyer l'email avec pièces jointes
        # Pour Office 365, on doit utiliser l'email du compte SMTP comme expéditeur
        # Mais on peut utiliser un nom d'affichage personnalisé
        # Utiliser l'email du compte SMTP (celui dans EMAIL_HOST_USER)
        from_email = settings.EMAIL_HOST_USER  # Utiliser l'email du compte SMTP
        # Format: "Nom d'affichage <email@domain.com>"
        display_name = "SECURIVISION noreply"
        from_email_formatted = f"{display_name} <{from_email}>"
        
        email = EmailMessage(
            subject=subject,
            body=message,
            from_email=from_email_formatted,  # Utiliser le format avec nom d'affichage
            to=recipients,
            attachments=attachments
        )
        
        try:
            email.send(fail_silently=False)  # Ne pas ignorer les erreurs pour voir ce qui se passe
            logger.info(f"✅ Email envoyé avec succès pour incident {incident.id}")
        except Exception as send_error:
            logger.error(f"❌ Erreur envoi email pour incident {incident.id}: {str(send_error)}")
            # Réessayer avec fail_silently=True pour ne pas bloquer
            try:
                email.send(fail_silently=True)
                logger.warning(f"⚠️ Tentative d'envoi silencieux pour incident {incident.id}")
            except:
                pass
            return False
        
        logger.info(f"Email envoyé pour incident {incident.id} à {len(recipients)} destinataire(s) avec {len(attachments)} pièce(s) jointe(s)")
        return True
        
    except Exception as e:
        logger.error(f"Erreur envoi email pour incident {incident.id}: {str(e)}")
        return False

def trigger_email_notification(incident_id):
    """
    Fonction pour déclencher l'envoi d'email en arrière-plan
    """
    def send_in_background():
        try:
            # Attendre un peu pour laisser les captures se créer
            import time
            time.sleep(5)  # Augmenter à 5 secondes pour laisser plus de temps aux captures
            
            incident = Incident.objects.get(id=incident_id)
            logger.info(f"📧 Tentative d'envoi email pour incident {incident_id}...")
            result = send_incident_email_with_captures(incident)
            if result:
                logger.info(f"✅ Email envoyé avec succès pour incident {incident_id}")
            else:
                logger.warning(f"⚠️ Échec envoi email pour incident {incident_id}")
        except Incident.DoesNotExist:
            logger.error(f"Incident {incident_id} non trouvé pour notification")
        except Exception as e:
            logger.error(f"Erreur dans thread notification: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
    
    # Lancer dans un thread
    thread = threading.Thread(target=send_in_background, daemon=True)
    thread.start()
    logger.info(f"Notification email programmée pour incident {incident_id}")

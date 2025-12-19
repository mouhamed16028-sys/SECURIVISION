"""
Système de simulation temporelle pour les tests SECURIVISION
Permet de tester les scénarios sans attendre les vraies heures
"""
import logging
from datetime import datetime, timedelta
from django.utils import timezone
from typing import Optional

logger = logging.getLogger(__name__)


class TimeSimulator:
    """
    Simulateur de temps pour les tests
    Permet de définir une heure spécifique ou d'avancer rapidement le temps
    """
    
    def __init__(self):
        self.simulation_time: Optional[datetime] = None
        self.simulation_speed: float = 1.0  # 1 = temps réel, >1 = accéléré
        self.base_time: Optional[datetime] = None  # Heure de base pour calculer l'avancement
        
    def set_test_time(self, datetime_string: str):
        """
        Définit une heure spécifique pour les tests
        
        Args:
            datetime_string: Format ISO "YYYY-MM-DD HH:MM:SS" ou "YYYY-MM-DDTHH:MM:SS"
        
        Exemple:
            simulator.set_test_time("2024-01-15 22:30:00")  # Simule la nuit
        """
        try:
            # Essayer format avec espace
            if ' ' in datetime_string:
                naive_time = datetime.strptime(datetime_string, "%Y-%m-%d %H:%M:%S")
            else:
                # Format ISO
                naive_time = datetime.fromisoformat(datetime_string.replace('Z', '+00:00'))
                # Si c'est déjà timezone-aware, extraire la partie naive
                if naive_time.tzinfo is not None:
                    naive_time = naive_time.replace(tzinfo=None)
            
            # Utiliser le timezone local actuel SANS conversion (garder l'heure exacte)
            # On prend le timezone de maintenant mais on garde l'heure exacte spécifiée
            now = timezone.now()
            # Créer un datetime avec le même timezone que maintenant mais avec l'heure spécifiée
            self.simulation_time = timezone.make_aware(naive_time, timezone.get_current_timezone())
            
            self.base_time = timezone.now()
            logger.info(f"⏰ Temps simulé défini: {self.simulation_time} (heure locale: {naive_time.strftime('%H:%M:%S')})")
            
        except Exception as e:
            logger.error(f"Erreur définition temps simulé: {e}")
            raise ValueError(f"Format de date invalide: {datetime_string}. Utilisez 'YYYY-MM-DD HH:MM:SS'")
    
    
    def get_current_time(self) -> datetime:
        """
        Retourne l'heure réelle ou simulée
        
        Returns:
            datetime: Heure actuelle (réelle ou simulée)
        """
        if self.simulation_time is None:
            return timezone.now()
        
        # Si simulation active, retourner directement le temps simulé (sans calcul d'élapsed)
        # Cela évite les décalages dus au temps écoulé
        # Pour les tests, on veut l'heure exacte spécifiée, pas une heure qui avance
        return self.simulation_time
    
    def fast_forward(self, minutes: int = 5):
        """
        Avance rapidement le temps simulé
        
        Args:
            minutes: Nombre de minutes à avancer
        """
        if self.simulation_time is None:
            logger.warning("Aucune simulation active. Utilisez set_test_time() d'abord.")
            return
        
        self.simulation_time += timedelta(minutes=minutes)
        logger.info(f"⏩ Temps avancé de {minutes} minutes. Nouvelle heure: {self.simulation_time}")
    
    def reset(self):
        """Réinitialise le simulateur et retourne au temps réel"""
        self.simulation_time = None
        self.base_time = None
        self.simulation_speed = 1.0
        logger.info("🔄 Simulation réinitialisée - Retour au temps réel")
    
    def is_simulation_active(self) -> bool:
        """Vérifie si une simulation est active"""
        return self.simulation_time is not None
    
    def get_status(self) -> dict:
        """
        Retourne le statut de la simulation
        
        Returns:
            dict avec: simulation_active, current_simulated_time, real_time
        """
        return {
            "simulation_active": self.is_simulation_active(),
            "current_simulated_time": self.get_current_time().isoformat() if self.is_simulation_active() else None,
            "real_time": timezone.now().isoformat(),
            "simulation_speed": self.simulation_speed
        }


# Instance globale du simulateur
time_simulator = TimeSimulator()









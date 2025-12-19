import logging
import json
import numpy as np
from typing import List, Optional, Tuple
from cameras.models import FaceEncoding, AuthorizedPerson

logger = logging.getLogger(__name__)


class FaceRecognitionService:
    """Service de reconnaissance faciale"""
    
    def __init__(self, threshold: float = None):
        """
        threshold: Seuil de similarité (0-1)
        Plus bas = plus tolérant, plus haut = plus strict
        Si None, charge depuis SystemConfig
        """
        if threshold is None:
            try:
                from api.models import SystemConfig
                threshold = float(SystemConfig.get_config('private_zone_face_recognition_threshold', 0.4))
            except:
                threshold = 0.4  # Valeur par défaut ajustée
        self.threshold = threshold
        self._encodings_cache = None
        self._persons_cache = None
    
    def load_encodings(self):
        """Charge tous les encodages en mémoire pour performance"""
        try:
            encodings = FaceEncoding.objects.select_related('person').filter(
                person__is_active=True
            )
            
            self._encodings_cache = []
            self._persons_cache = []
            loaded_count = 0
            skipped_count = 0
            
            for face_enc in encodings:
                try:
                    encoding_array = face_enc.get_encoding_array()
                    if encoding_array is not None and len(encoding_array) > 0:
                        # S'assurer que c'est un array numpy 1D
                        if not isinstance(encoding_array, np.ndarray):
                            encoding_array = np.array(encoding_array, dtype=np.float32)
                        
                        # Normaliser l'encodage lors du chargement
                        norm = np.linalg.norm(encoding_array)
                        if norm > 0:
                            encoding_array = encoding_array / norm
                            self._encodings_cache.append(encoding_array)
                            self._persons_cache.append(face_enc.person)
                            loaded_count += 1
                        else:
                            logger.warning(f"Encodage {face_enc.id} a une norme nulle, ignoré")
                            skipped_count += 1
                    else:
                        logger.warning(f"Encodage {face_enc.id} est None ou vide, ignoré")
                        skipped_count += 1
                except Exception as e:
                    logger.error(f"Erreur traitement encodage {face_enc.id}: {e}")
                    skipped_count += 1
            
            logger.info(f"Chargé {loaded_count} encodages faciaux valides (ignoré: {skipped_count})")
            return True
            
        except Exception as e:
            logger.error(f"Erreur chargement encodages: {e}")
            return False
    
    def recognize_face(self, face_embedding: List[float]) -> Tuple[Optional[AuthorizedPerson], float]:
        """
        Reconnaît une personne à partir d'un embedding facial
        
        Returns:
            (personne, score_similarité) ou (None, 0.0)
        """
        if not self._encodings_cache:
            self.load_encodings()
        
        if not self._encodings_cache:
            logger.warning("Aucun encodage disponible pour la reconnaissance")
            return None, 0.0
        
        # Vérifier que face_embedding n'est pas vide
        if face_embedding is None or len(face_embedding) == 0:
            logger.warning("Embedding facial vide ou None")
            return None, 0.0
        
        try:
            # Convertir en numpy array et normaliser
            query_encoding = np.array(face_embedding, dtype=np.float32)
            
            # Vérifier les dimensions
            if len(query_encoding.shape) != 1:
                logger.error(f"Embedding invalide: shape {query_encoding.shape} (attendu: 1D)")
                return None, 0.0
            
            # Normaliser l'embedding de requête
            query_norm = np.linalg.norm(query_encoding)
            if query_norm > 0:
                query_encoding = query_encoding / query_norm
            else:
                logger.warning("Norme de l'embedding de requête est 0")
                return None, 0.0
            
            # Calculer les similarités
            best_match = None
            best_score = 0.0
            all_scores = []
            
            for i, stored_encoding in enumerate(self._encodings_cache):
                # S'assurer que stored_encoding est un array numpy 1D
                if not isinstance(stored_encoding, np.ndarray):
                    stored_encoding = np.array(stored_encoding, dtype=np.float32)
                
                # Vérifier les dimensions
                if len(stored_encoding.shape) != 1:
                    logger.warning(f"Encodage stocké invalide (index {i}): shape {stored_encoding.shape}")
                    continue
                
                # Normaliser l'encodage stocké
                stored_norm = np.linalg.norm(stored_encoding)
                if stored_norm > 0:
                    stored_encoding_normalized = stored_encoding / stored_norm
                else:
                    logger.warning(f"Norme de l'encodage stocké (index {i}) est 0")
                    continue
                
                # Calcul similarité cosinus (les deux vecteurs sont déjà normalisés)
                similarity = np.dot(query_encoding, stored_encoding_normalized)
                all_scores.append(similarity)
                
                # Garder le meilleur match au-dessus du seuil
                if similarity > best_score:
                    best_score = similarity
                    if similarity >= self.threshold:
                        best_match = self._persons_cache[i]
            
            # Log détaillé pour débogage
            if all_scores:
                logger.debug(f"Scores de similarité: min={min(all_scores):.3f}, max={max(all_scores):.3f}, mean={np.mean(all_scores):.3f}")
            
            if best_match:
                logger.info(f"✅ Personne reconnue: {best_match.name} (score: {best_score:.3f}, seuil: {self.threshold:.3f})")
            else:
                logger.info(f"❌ Aucune correspondance (meilleur score: {best_score:.3f}, seuil: {self.threshold:.3f})")
            
            return best_match, best_score
            
        except Exception as e:
            logger.error(f"Erreur reconnaissance faciale: {e}", exc_info=True)
            return None, 0.0
    
    def is_person_authorized(self, face_embedding: List[float]) -> Tuple[bool, Optional[AuthorizedPerson]]:
        """
        Vérifie si une personne est autorisée
        
        Returns:
            (est_autorisé, personne) ou (False, None)
        """
        person, score = self.recognize_face(face_embedding)
        return (person is not None, person)
    
    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calcule la similarité cosinus entre deux vecteurs"""
        dot_product = np.dot(a, b)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        
        if norm_a == 0 or norm_b == 0:
            return 0.0
        
        return dot_product / (norm_a * norm_b)
    
    def _euclidean_distance(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calcule la distance euclidienne entre deux vecteurs"""
        return np.linalg.norm(a - b)
    
    def add_face_encoding(self, person: AuthorizedPerson, encoding: List[float], encoding_type: str = "facenet"):
        """Ajoute un nouvel encodage facial"""
        try:
            # Convertir en JSON
            encoding_json = json.dumps([float(x) for x in encoding])
            
            # Créer l'encodage
            face_enc = FaceEncoding.objects.create(
                person=person,
                encoding=encoding_json,
                encoding_type=encoding_type
            )
            
            # Invalider le cache
            self._encodings_cache = None
            self._persons_cache = None
            
            logger.info(f"Encodage ajouté pour {person.name}")
            return face_enc
            
        except Exception as e:
            logger.error(f"Erreur ajout encodage: {e}")
            return None


# Instance globale
face_recognition_service = FaceRecognitionService()







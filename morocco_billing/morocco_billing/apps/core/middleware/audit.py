"""
Middleware d'Audit pour Conformité Légale Marocaine

Conformité CGI/DGI:
- Journalisation complète de toutes les actions sensibles
- Conservation ≥ 10 ans des logs d'audit
- Traçabilité: Qui, Quoi, Quand, Où (IP)

Références légales:
- Code Général des Impôts (CGI) - Article 214
- Circulaires DGI sur la facturation électronique
"""

import logging
import json
from datetime import datetime
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth import get_user_model

logger = logging.getLogger('audit')


class AuditMiddleware(MiddlewareMixin):
    """
    Middleware qui journalise toutes les opérations CRUD sensibles.
    
    Obligatoire pour conformité légale marocaine:
    - Factures, avoirs, devis
    - Mouvements de stock
    - Paiements
    - Modifications de données critiques
    """
    
    def process_request(self, request):
        # Stocker l'heure de début pour calculer durée requête
        request.audit_start_time = datetime.now()
        return None
    
    def process_response(self, request, response):
        # Logger les actions sensibles POST/PUT/DELETE
        if request.method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            self._log_action(request, response)
        return response
    
    def _log_action(self, request, response):
        """Journaliser une action pour audit légal."""
        User = get_user_model()
        
        audit_entry = {
            'timestamp': datetime.now().isoformat(),
            'user_id': request.user.id if request.user.is_authenticated else None,
            'username': request.user.username if request.user.is_authenticated else 'anonymous',
            'method': request.method,
            'path': request.path,
            'status_code': response.status_code,
            'ip_address': self._get_client_ip(request),
            'user_agent': request.META.get('HTTP_USER_AGENT', '')[:255],
        }
        
        # Logger en JSON structuré pour archivage
        logger.info(json.dumps(audit_entry))
    
    def _get_client_ip(self, request):
        """Récupérer l'adresse IP réelle du client."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip

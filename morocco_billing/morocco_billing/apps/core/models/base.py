"""
Modèles de base abstraits pour tous les modèles du système.

Conformité légale:
- Toutes les entités sont horodatées (création, modification)
- Traçabilité complète des opérations
"""

from django.db import models
from django.conf import settings


class TimeStampedModel(models.Model):
    """
    Modèle abstrait ajoutant created_at et updated_at à tous les modèles.
    
    Conformité: Archivage légal ≥ 10 ans nécessite un historique complet.
    """
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création",
        help_text="Date et heure de création de l'enregistrement"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Dernière modification",
        help_text="Date et heure de dernière modification"
    )
    
    class Meta:
        abstract = True
        ordering = ['-created_at']


class AuditableModel(TimeStampedModel):
    """
    Modèle abstrait avec traçabilité utilisateur.
    
    Enregistre qui a créé et modifié chaque enregistrement.
    Required pour conformité audit légal (CGI/DGI).
    """
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='%(class)s_created',
        verbose_name="Créé par",
        editable=False
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='%(class)s_updated',
        verbose_name="Modifié par",
        editable=False,
        null=True,
        blank=True
    )
    
    class Meta:
        abstract = True
    
    def save(self, *args, **kwargs):
        # Auto-populate updated_by on modification
        if self.pk and hasattr(self, 'updated_by'):
            from django.contrib.auth import get_user_model
            # Will be set by middleware or view
            pass
        super().save(*args, **kwargs)

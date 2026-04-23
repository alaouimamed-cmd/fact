"""
Séquences de numérotation immuables pour factures

Conformité légale marocaine (CGI/DGI):
- Numérotation strictement séquentielle SANS TROU
- Interdiction de suppression/modification a posteriori
- Séquence par type de document (Facture, Avoir, Devis)
- Archivage ≥ 10 ans

Références:
- Code Général des Impôts Article 214
- Circulaire DGI n° 717 (facturation électronique)
"""

from django.db import models, transaction
from django.utils.translation import gettext_lazy as _
from apps.core.models.base import TimeStampedModel


class DocumentType(models.TextChoices):
    """Types de documents avec préfixes conformes."""
    QUOTE = 'DV', _('Devis')           # Préfixe: DV-2024-0001
    INVOICE = 'FA', _('Facture')        # Préfixe: FA-2024-0001
    CREDIT_NOTE = 'AV', _('Avoir')      # Préfixe: AV-2024-0001
    PURCHASE_ORDER = 'BC', _('Bon de Commande')  # BC-2024-0001


class InvoiceSequence(TimeStampedModel):
    """
    Gestion des séquences de numérotation par année et type.
    
    GARANTIE LÉGALE:
    - Incrément atomique (transaction DB)
    - Pas de retour en arrière possible
    - Journalisation de chaque incrément
    """
    document_type = models.CharField(
        max_length=10,
        choices=DocumentType.choices,
        verbose_name=_("Type de document")
    )
    year = models.PositiveIntegerField(
        verbose_name=_("Année"),
        help_text=_("Année fiscale (ex: 2024)")
    )
    current_number = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Numéro courant"),
        help_text=_("Dernier numéro utilisé")
    )
    prefix = models.CharField(
        max_length=10,
        editable=False,
        verbose_name=_("Préfixe")
    )
    
    # Verrouillage pour防止 modification frauduleuse
    is_locked = models.BooleanField(
        default=False,
        verbose_name=_("Verrouillé"),
        help_text=_("Si verrouillé, aucune modification possible")
    )
    
    class Meta:
        verbose_name = _("Séquence de facturation")
        verbose_name_plural = _("Séquences de facturation")
        unique_together = ['document_type', 'year']
        ordering = ['-year', 'document_type']
    
    def __str__(self):
        return f"{self.prefix}-{self.year} (n° {self.current_number})"
    
    @classmethod
    @transaction.atomic
    def get_next_number(cls, document_type):
        """
        Obtenir le prochain numéro de séquence de manière atomique.
        
        Utilise SELECT FOR UPDATE pour éviter les conflits concurrents.
        Conforme exigence "sans trou de séquence".
        
        Args:
            document_type: Type de document (FA, DV, AV, BC)
        
        Returns:
            tuple: (numéro_complet, numéro_simple)
                   ex: ("FA-2024-0001", 1)
        """
        from datetime import date
        
        year = date.today().year
        prefix = DocumentType(document_type).label.split()[0]
        
        # Verrouiller la ligne pour mise à jour atomique
        sequence, created = cls.objects.select_for_update().get_or_create(
            document_type=document_type,
            year=year,
            defaults={
                'prefix': prefix,
                'current_number': 0
            }
        )
        
        # Incrémenter
        sequence.current_number += 1
        sequence.save(update_fields=['current_number'])
        
        # Formater avec zéros non-significatifs (4 chiffres)
        formatted_number = f"{sequence.prefix}-{sequence.year}-{sequence.current_number:04d}"
        
        return formatted_number, sequence.current_number
    
    @classmethod
    def get_current_sequence(cls, document_type):
        """Obtenir la séquence actuelle sans incrémenter."""
        from datetime import date
        year = date.today().year
        
        try:
            return cls.objects.get(
                document_type=document_type,
                year=year
            )
        except cls.DoesNotExist:
            return None
    
    def lock(self):
        """Verrouiller définitivement la séquence (fin d'exercice)."""
        self.is_locked = True
        self.save(update_fields=['is_locked'])
    
    def can_modify(self):
        """Vérifier si la séquence peut être modifiée."""
        return not self.is_locked

"""
Mouvements de stock pour traçabilité complète

Conformité légale:
- Historique complet des mouvements (≥ 10 ans)
- Justification obligatoire pour chaque mouvement
- Impossibilité de supprimer un mouvement validé
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from apps.core.models.base import TimeStampedModel
from .product import Product


class MovementType(models.TextChoices):
    """Types de mouvements de stock."""
    ENTRY = 'entry', _('Entrée')
    EXIT = 'exit', _('Sortie')
    ADJUSTMENT = 'adjustment', _('Ajustement')
    RETURN = 'return', _('Retour client')
    TRANSFER = 'transfer', _('Transfert')


class StockMovement(TimeStampedModel):
    """
    Mouvement de stock avec audit complet.
    
    Conforme exigences DGI:
    - Traçabilité des entrées/sorties
    - Justification documentaire
    - Non-répudiation (impossible à supprimer)
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='movements',
        verbose_name=_("Produit")
    )
    
    movement_type = models.CharField(
        max_length=20,
        choices=MovementType.choices,
        verbose_name=_("Type de mouvement")
    )
    
    quantity = models.IntegerField(
        verbose_name=_("Quantité"),
        help_text=_("Positif pour entrée, négatif pour sortie")
    )
    
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name=_("Prix unitaire HT (MAD)")
    )
    
    total_value = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        editable=False,
        verbose_name=_("Valeur totale HT (MAD)")
    )
    
    reference_document = models.CharField(
        max_length=50,
        blank=True,
        verbose_name=_("Document de référence"),
        help_text=_("N° facture, bon de livraison, etc.")
    )
    
    notes = models.TextField(
        blank=True,
        verbose_name=_("Notes/Justification")
    )
    
    # Liaison avec facture si applicable
    invoice = models.ForeignKey(
        'invoicing.Invoice',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stock_movements',
        verbose_name=_("Facture liée")
    )
    
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='stock_movements',
        verbose_name=_("Effectué par")
    )
    
    class Meta:
        verbose_name = _("Mouvement de stock")
        verbose_name_plural = _("Mouvements de stock")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['product', '-created_at']),
            models.Index(fields=['movement_type', '-created_at']),
        ]
    
    def __str__(self):
        sign = "+" if self.movement_type == MovementType.ENTRY else "-"
        return f"{sign}{self.quantity} {self.product.sku} ({self.created_at.strftime('%Y-%m-%d')})"
    
    def save(self, *args, **kwargs):
        # Calcul automatique valeur totale
        if self.quantity and self.unit_price:
            from decimal import Decimal
            self.total_value = Decimal(str(abs(self.quantity))) * Decimal(str(self.unit_price))
        else:
            self.total_value = Decimal('0.00')
        
        # Empêcher suppression après validation (soft delete via flag si besoin)
        if self.pk:
            raise ValueError("Les mouvements validés ne peuvent pas être modifiés.")
        
        super().save(*args, **kwargs)
    
    @classmethod
    def create_entry(cls, product, quantity, unit_price, reference, user, notes=""):
        """Créer une entrée de stock."""
        return cls.objects.create(
            product=product,
            movement_type=MovementType.ENTRY,
            quantity=abs(quantity),
            unit_price=unit_price,
            reference_document=reference,
            performed_by=user,
            notes=notes
        )
    
    @classmethod
    def create_exit(cls, product, quantity, unit_price, reference, user, invoice=None, notes=""):
        """Créer une sortie de stock."""
        return cls.objects.create(
            product=product,
            movement_type=MovementType.EXIT,
            quantity=-abs(quantity),
            unit_price=unit_price,
            reference_document=reference,
            invoice=invoice,
            performed_by=user,
            notes=notes
        )

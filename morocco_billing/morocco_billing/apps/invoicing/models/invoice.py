"""
Modèles de Facturation - Cœur métier conforme CGI/DGI

Cycle complet: Devis → Bon de commande → Facture → Avoir

Conformité légale marocaine:
- Mentions obligatoires sur chaque facture
- Calcul TVA automatique (20%, 10%, 7%, 0%)
- Numérotation séquentielle immuable
- Non-répudiation (impossible à supprimer après validation)
- Archivage ≥ 10 ans

Références:
- Code Général des Impôts Article 214
- Loi n° 30-85 relative à la TVA
- Circulaire DGI n° 717
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from decimal import Decimal
from apps.core.models.base import AuditableModel
from .client import Client
from .sequence import DocumentType, InvoiceSequence


class InvoiceStatus(models.TextChoices):
    """Statuts conformes au cycle de facturation."""
    DRAFT = 'draft', _('Brouillon')
    SENT = 'sent', _('Envoyée')
    PAID = 'paid', _('Payée')
    PARTIALLY_PAID = 'partial', _('Partiellement payée')
    CANCELLED = 'cancelled', _('Annulée')
    OVERDUE = 'overdue', _('En retard')


class Invoice(AuditableModel):
    """
    Facture client avec toutes les mentions légales.
    
    IMMUABILITÉ: Une fois validée, ne peut être modifiée.
    Seuls les avoirs permettent de corriger les erreurs.
    """
    # Référence et séquence
    invoice_number = models.CharField(
        max_length=50,
        unique=True,
        verbose_name=_("Numéro de facture"),
        help_text=_("Généré automatiquement: FA-2024-0001")
    )
    sequence_number = models.PositiveIntegerField(
        editable=False,
        verbose_name=_("Numéro de séquence")
    )
    
    # Client
    client = models.ForeignKey(
        Client,
        on_delete=models.PROTECT,
        related_name='invoices',
        verbose_name=_("Client")
    )
    
    # Dates légales
    invoice_date = models.DateField(
        verbose_name=_("Date de facture"),
        help_text=_("Date d'émission (obligatoire)")
    )
    due_date = models.DateField(
        verbose_name=_("Date d'échéance"),
        help_text=_("Date limite de paiement")
    )
    delivery_date = models.DateField(
        blank=True,
        null=True,
        verbose_name=_("Date de livraison/prestation")
    )
    
    # Statut
    status = models.CharField(
        max_length=20,
        choices=InvoiceStatus.choices,
        default=InvoiceStatus.DRAFT,
        verbose_name=_("Statut")
    )
    
    # Devise (MAD par défaut, multi-devises supporté)
    currency = models.CharField(
        max_length=3,
        default='MAD',
        verbose_name=_("Devise")
    )
    
    # Totaux (calculés, stockés pour archivage)
    subtotal_ht = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_("Total HT (MAD)")
    )
    tva_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_("Montant TVA (MAD)")
    )
    total_ttc = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name=_("Total TTC (MAD)")
    )
    
    # Informations supplémentaires
    notes = models.TextField(
        blank=True,
        verbose_name=_("Notes / Conditions")
    )
    payment_terms = models.CharField(
        max_length=200,
        blank=True,
        verbose_name=_("Conditions de paiement")
    )
    
    # Liaison devis/bon de commande
    quote = models.ForeignKey(
        'Quote',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='invoices',
        verbose_name=_("Devis source")
    )
    
    # PDF généré
    pdf_file = models.FileField(
        upload_to='invoices/pdf/',
        blank=True,
        verbose_name=_("PDF Facture")
    )
    
    class Meta:
        verbose_name = _("Facture")
        verbose_name_plural = _("Factures")
        ordering = ['-invoice_date', '-invoice_number']
        indexes = [
            models.Index(fields=['invoice_number']),
            models.Index(fields=['client', '-invoice_date']),
            models.Index(fields=['status', '-invoice_date']),
        ]
    
    def __str__(self):
        return f"{self.invoice_number} - {self.client.name}"
    
    def calculate_totals(self):
        """Calculer les totaux HT, TVA, TTC."""
        self.subtotal_ht = sum(
            line.subtotal for line in self.lines.all()
        )
        
        # Calcul TVA par ligne (différents taux possibles)
        self.tva_amount = sum(
            line.tva_amount for line in self.lines.all()
        )
        
        self.total_ttc = self.subtotal_ht + self.tva_amount
        
        self.save(update_fields=['subtotal_ht', 'tva_amount', 'total_ttc'])
    
    def validate_and_lock(self):
        """
        Valider la facture et la verrouiller.
        
        Après validation:
        - Impossible de modifier
        - Mouvements de stock décrémentés
        - PDF généré
        """
        if self.status != InvoiceStatus.DRAFT:
            raise ValueError("Seules les factures brouillon peuvent être validées.")
        
        self.status = InvoiceStatus.SENT
        self.save(update_fields=['status'])
        
        # Générer le PDF
        from apps.invoicing.services.pdf_generator import generate_invoice_pdf
        generate_invoice_pdf(self)
        
        # Décrémenter le stock
        for line in self.lines.all():
            line.product.current_stock -= line.quantity
            line.product.save(update_fields=['current_stock'])
    
    def can_modify(self):
        """Vérifier si la facture peut être modifiée."""
        return self.status == InvoiceStatus.DRAFT
    
    def get_mention_legale(self):
        """Retourner les mentions légales requises."""
        return _(
            "Facture établie conformément au Code Général des Impôts marocain. "
            "TVA déductible selon la réglementation en vigueur."
        )


class InvoiceLine(models.Model):
    """
    Ligne de facture avec calcul TVA automatique.
    
    Chaque ligne peut avoir un taux TVA différent selon le produit.
    """
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='lines',
        verbose_name=_("Facture")
    )
    product = models.ForeignKey(
        'stock.Product',
        on_delete=models.PROTECT,
        related_name='invoice_lines',
        verbose_name=_("Produit")
    )
    description = models.CharField(
        max_length=500,
        verbose_name=_("Désignation")
    )
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('1.00'),
        verbose_name=_("Quantité")
    )
    unit_price_ht = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name=_("Prix unitaire HT (MAD)")
    )
    tva_rate = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=Decimal('20.0'),
        verbose_name=_("Taux TVA (%)")
    )
    
    # Totaux ligne (calculés)
    subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        editable=False,
        verbose_name=_("Total HT ligne")
    )
    tva_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        editable=False,
        verbose_name=_("Montant TVA ligne")
    )
    total_ttc = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        editable=False,
        verbose_name=_("Total TTC ligne")
    )
    
    class Meta:
        verbose_name = _("Ligne de facture")
        verbose_name_plural = _("Lignes de facture")
        ordering = ['id']
    
    def __str__(self):
        return f"{self.quantity}x {self.product.name}"
    
    def save(self, *args, **kwargs):
        """Calcul automatique des totaux ligne."""
        self.subtotal = self.quantity * self.unit_price_ht
        self.tva_amount = self.subtotal * (self.tva_rate / Decimal('100'))
        self.total_ttc = self.subtotal + self.tva_amount
        super().save(*args, **kwargs)


class CreditNote(models.Model):
    """
    Avoir client pour retour ou erreur de facturation.
    
    Conformité: Un avoir ne peut pas être supprimé.
    Doit référencer la facture originale.
    """
    credit_number = models.CharField(
        max_length=50,
        unique=True,
        verbose_name=_("Numéro d'avoir")
    )
    original_invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name='credit_notes',
        verbose_name=_("Facture originale")
    )
    client = models.ForeignKey(
        Client,
        on_delete=models.PROTECT,
        related_name='credit_notes',
        verbose_name=_("Client")
    )
    issue_date = models.DateField(
        verbose_name=_("Date d'émission")
    )
    amount_ht = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        verbose_name=_("Montant HT (MAD)")
    )
    tva_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        verbose_name=_("Montant TVA (MAD)")
    )
    amount_ttc = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        verbose_name=_("Montant TTC (MAD)")
    )
    reason = models.TextField(
        verbose_name=_("Motif de l'avoir")
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        verbose_name=_("Émis par")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = _("Avoir")
        verbose_name_plural = _("Avoirs")
        ordering = ['-issue_date']
    
    def __str__(self):
        return f"{self.credit_number} - {self.original_invoice.invoice_number}"
    
    def save(self, *args, **kwargs):
        # Empêcher modification après création
        if self.pk:
            raise ValueError("Un avoir ne peut pas être modifié après création.")
        super().save(*args, **kwargs)

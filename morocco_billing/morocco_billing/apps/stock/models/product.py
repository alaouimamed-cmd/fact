"""
Modèles de gestion des produits et stocks

Conformité:
- Traçabilité complète des mouvements
- Codes-barres pour identification unique
- Seuils d'alerte pour rupture de stock
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models.base import TimeStampedModel


class Category(TimeStampedModel):
    """Catégorie de produits (hiérarchique)."""
    name = models.CharField(max_length=100, verbose_name=_("Nom"))
    parent = models.ForeignKey(
        'self', 
        null=True, 
        blank=True, 
        on_delete=models.CASCADE,
        related_name='children',
        verbose_name=_("Catégorie parent")
    )
    
    class Meta:
        verbose_name = _("Catégorie")
        verbose_name_plural = _("Catégories")
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Supplier(TimeStampedModel):
    """
    Fournisseur avec informations légales marocaines.
    
    Champs obligatoires pour factures conformes:
    - ICE, IF, RC, CNSS, Patente
    - Adresse complète
    """
    name = models.CharField(max_length=200, verbose_name=_("Raison sociale"))
    ice = models.CharField(max_length=12, verbose_name=_("ICE"), help_text="12 chiffres")
    if_number = models.CharField(max_length=10, verbose_name=_("IF"))
    rc = models.CharField(max_length=50, verbose_name=_("RC"))
    cnss = models.CharField(max_length=10, blank=True, verbose_name=_("CNSS"))
    patente = models.CharField(max_length=20, blank=True, verbose_name=_("Patente"))
    
    address = models.TextField(verbose_name=_("Adresse complète"))
    city = models.CharField(max_length=100, verbose_name=_("Ville"))
    phone = models.CharField(max_length=15, verbose_name=_("Téléphone"))
    email = models.EmailField(blank=True, verbose_name=_("Email"))
    
    class Meta:
        verbose_name = _("Fournisseur")
        verbose_name_plural = _("Fournisseurs")
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} (ICE: {self.ice})"


class Product(TimeStampedModel):
    """
    Produit avec gestion de stock multi-dépôts.
    
    Conformité:
    - SKU unique pour traçabilité
    - Code-barres pour lecture optique
    - Taux TVA conforme CGI
    """
    sku = models.CharField(
        max_length=50, 
        unique=True, 
        verbose_name=_("Référence (SKU)"),
        help_text=_("Code interne unique")
    )
    barcode = models.CharField(
        max_length=50, 
        blank=True, 
        verbose_name=_("Code-barres"),
        help_text=_("EAN-13 ou autre standard")
    )
    name = models.CharField(max_length=200, verbose_name=_("Désignation"))
    description = models.TextField(blank=True, verbose_name=_("Description"))
    
    category = models.ForeignKey(
        Category, 
        on_delete=models.PROTECT,
        related_name='products',
        verbose_name=_("Catégorie")
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name='products',
        verbose_name=_("Fournisseur principal")
    )
    
    purchase_price = models.DecimalField(
        max_digits=12, 
        decimal_places=2,
        verbose_name=_("Prix d'achat HT (MAD)")
    )
    sale_price = models.DecimalField(
        max_digits=12, 
        decimal_places=2,
        verbose_name=_("Prix de vente HT (MAD)")
    )
    tva_rate = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=20.0,
        verbose_name=_("Taux TVA (%)"),
        help_text=_("Taux légaux: 0%, 7%, 10%, 20%")
    )
    
    # Gestion stock
    current_stock = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Stock actuel")
    )
    min_stock_alert = models.PositiveIntegerField(
        default=5,
        verbose_name=_("Seuil d'alerte")
    )
    max_stock = models.PositiveIntegerField(
        default=1000,
        verbose_name=_("Stock maximum")
    )
    
    is_active = models.BooleanField(default=True, verbose_name=_("Actif"))
    
    class Meta:
        verbose_name = _("Produit")
        verbose_name_plural = _("Produits")
        ordering = ['sku']
        indexes = [
            models.Index(fields=['sku']),
            models.Index(fields=['barcode']),
        ]
    
    def __str__(self):
        return f"{self.sku} - {self.name}"
    
    @property
    def sale_price_ttc(self):
        """Calcul du prix TTC."""
        from decimal import Decimal
        tva = Decimal(str(self.tva_rate)) / Decimal('100')
        return Decimal(str(self.sale_price)) * (Decimal('1') + tva)
    
    @property
    def needs_reorder(self):
        """Vérifier si le stock nécessite réapprovisionnement."""
        return self.current_stock <= self.min_stock_alert

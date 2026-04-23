"""
Modèle Client avec informations légales marocaines

Conformité CGI/DGI - Champs obligatoires sur factures:
- Raison sociale ou nom complet
- Adresse complète
- ICE (Identifiant Commun de l'Entreprise) - 12 chiffres
- IF (Identifiant Fiscal)
- RC (Registre de Commerce)
- CNSS (si employeur)
- Patente (Taxe professionnelle)

Références:
- Code Général des Impôts Article 214
- Loi n° 30-85 relative à la TVA
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models.base import TimeStampedModel
from apps.core.utils.validators import (
    validate_ice, validate_if, validate_rc, 
    validate_cnss, validate_patente
)


class ClientType(models.TextChoices):
    """Type de client pour traitement fiscal approprié."""
    COMPANY = 'company', _('Société')
    INDIVIDUAL = 'individual', _('Particulier')
    ADMINISTRATION = 'administration', _('Administration')
    FOREIGN = 'foreign', _('Étranger (Export)')


class Client(TimeStampedModel):
    """
    Client avec toutes les mentions légales requises.
    
    Les champs ICE/IF/RC sont obligatoires pour les sociétés marocaines.
    Pour les particuliers, seuls nom et adresse sont requis.
    """
    client_type = models.CharField(
        max_length=20,
        choices=ClientType.choices,
        default=ClientType.COMPANY,
        verbose_name=_("Type de client")
    )
    
    # Identification
    name = models.CharField(
        max_length=200,
        verbose_name=_("Raison sociale / Nom complet")
    )
    
    # Identifiants légaux (obligatoires pour sociétés)
    ice = models.CharField(
        max_length=12,
        blank=True,
        verbose_name=_("ICE"),
        help_text=_("12 chiffres obligatoire pour sociétés"),
        validators=[validate_ice]
    )
    if_number = models.CharField(
        max_length=10,
        blank=True,
        verbose_name=_("IF"),
        validators=[validate_if]
    )
    rc = models.CharField(
        max_length=50,
        blank=True,
        verbose_name=_("RC"),
        validators=[validate_rc]
    )
    cnss = models.CharField(
        max_length=10,
        blank=True,
        verbose_name=_("CNSS"),
        validators=[validate_cnss]
    )
    patente = models.CharField(
        max_length=20,
        blank=True,
        verbose_name=_("Patente"),
        validators=[validate_patente]
    )
    
    # Coordonnées
    address = models.TextField(
        verbose_name=_("Adresse complète")
    )
    city = models.CharField(
        max_length=100,
        verbose_name=_("Ville")
    )
    postal_code = models.CharField(
        max_length=10,
        blank=True,
        verbose_name=_("Code postal")
    )
    country = models.CharField(
        max_length=100,
        default="Maroc",
        verbose_name=_("Pays")
    )
    
    phone = models.CharField(
        max_length=15,
        verbose_name=_("Téléphone")
    )
    email = models.EmailField(
        blank=True,
        verbose_name=_("Email")
    )
    website = models.URLField(
        blank=True,
        verbose_name=_("Site web")
    )
    
    # Contact principal
    contact_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_("Personne à contacter")
    )
    
    # Conditions commerciales
    payment_terms = models.CharField(
        max_length=200,
        blank=True,
        verbose_name=_("Conditions de paiement"),
        help_text=_("ex: 30 jours fin de mois, comptant, etc.")
    )
    credit_limit = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name=_("Limite de crédit (MAD)")
    )
    
    # Statut
    is_active = models.BooleanField(
        default=True,
        verbose_name=_("Actif")
    )
    
    class Meta:
        verbose_name = _("Client")
        verbose_name_plural = _("Clients")
        ordering = ['name']
        indexes = [
            models.Index(fields=['ice']),
            models.Index(fields=['client_type']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_client_type_display()})"
    
    def clean(self):
        """Validation conforme exigences légales."""
        from django.core.exceptions import ValidationError
        
        # Pour les sociétés marocaines, ICE est obligatoire
        if self.client_type == ClientType.COMPANY and not self.ice:
            raise ValidationError(
                _("L'ICE est obligatoire pour les sociétés marocaines.")
            )
    
    @property
    def full_address(self):
        """Retourner l'adresse complète formatée."""
        parts = [self.address, self.city]
        if self.postal_code:
            parts.insert(1, self.postal_code)
        if self.country and self.country != "Maroc":
            parts.append(self.country)
        return "\n".join(filter(None, parts))
    
    @property
    def requires_tva(self):
        """Vérifier si le client est assujetti à la TVA."""
        # Exportations = exonéré TVA (taux 0%)
        return self.client_type != ClientType.FOREIGN

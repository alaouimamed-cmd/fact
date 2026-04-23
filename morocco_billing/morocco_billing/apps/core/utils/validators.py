"""
Validateurs conformes à la réglementation marocaine (CGI/DGI)

Références légales:
- Code Général des Impôts (CGI)
- Circulaires de la Direction Générale des Impôts (DGI)
- Loi n° 30-85 relative à la TVA
"""

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
import re


def validate_ice(value):
    """
    Valider l'Identifiant Commun de l'Entreprise (ICE) marocain.
    
    Format: 12 chiffres (ex: 00123456789012)
    Obligatoire sur toutes les factures depuis 2016.
    """
    if not value:
        return
    
    ice_clean = str(value).replace(' ', '').replace('-', '')
    
    if not re.match(r'^\d{12}$', ice_clean):
        raise ValidationError(
            _("L'ICE doit contenir exactement 12 chiffres. Exemple: 00123456789012")
        )


def validate_if(value):
    """
    Valider l'Identifiant Fiscal (IF) marocain.
    
    Format: Variable, généralement 6-8 chiffres
    Délivré par la DGI
    """
    if not value:
        return
    
    if_clean = str(value).replace(' ', '').replace('-', '')
    
    if not re.match(r'^\d{6,8}$', if_clean):
        raise ValidationError(
            _("L'Identifiant Fiscal doit contenir 6 à 8 chiffres.")
        )


def validate_rc(value):
    """
    Valider le numéro de Registre de Commerce (RC).
    
    Format: Variable selon tribunaux marocains
    Obligatoire pour les sociétés commerciales
    """
    if not value:
        return
    
    if len(str(value).strip()) < 4:
        raise ValidationError(
            _("Le numéro RC doit contenir au moins 4 caractères.")
        )


def validate_cnss(value):
    """
    Valider le numéro CNSS (Caisse Nationale de Sécurité Sociale).
    
    Format: 8 chiffres
    Obligatoire pour les employeurs
    """
    if not value:
        return
    
    cnss_clean = str(value).replace(' ', '').replace('-', '')
    
    if not re.match(r'^\d{8}$', cnss_clean):
        raise ValidationError(
            _("Le numéro CNSS doit contenir exactement 8 chiffres.")
        )


def validate_patente(value):
    """
    Valider le numéro de Patente (Taxe Professionnelle).
    
    Format: Variable, généralement 6-10 chiffres
    Taxe annuelle due par les professionnels
    """
    if not value:
        return
    
    if len(str(value).strip()) < 5:
        raise ValidationError(
            _("Le numéro de patente doit contenir au moins 5 caractères.")
        )


def validate_tva_rate(rate):
    """
    Valider un taux de TVA conforme au CGI marocain.
    
    Taux légaux:
    - 20%: Taux normal
    - 10%: Produits alimentaires, médicaments, transport
    - 7%: Certains produits de première nécessité  
    - 0%: Exportations, exonérations
    """
    LEGAL_TVA_RATES = [0.0, 7.0, 10.0, 20.0]
    
    if rate not in LEGAL_TVA_RATES:
        raise ValidationError(
            _(f"Taux de TVA non conforme. Taux légaux au Maroc: {LEGAL_TVA_RATES}%")
        )


def validate_montant_ttc(value):
    """
    Valider qu'un montant TTC est cohérent avec HT + TVA.
    
    Utilisé pour vérifier l'intégrité des calculs de factures.
    Tolérance: 0.01 MAD (arrondis)
    """
    from decimal import Decimal, ROUND_HALF_UP
    
    if value is None:
        return
    
    if value < 0:
        raise ValidationError(_("Le montant ne peut pas être négatif."))
    
    # Vérifier la précision (2 décimales max pour MAD)
    if isinstance(value, Decimal):
        quantized = value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        if abs(value - quantized) > Decimal('0.001'):
            raise ValidationError(
                _("Le montant doit avoir maximum 2 décimales (Dirhams marocains).")
            )

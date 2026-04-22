"""
Exceptions métier pour la conformité fiscale marocaine.
"""


class BusinessError(Exception):
    """Exception de base pour les erreurs métier."""
    pass


class InvoiceSequenceError(BusinessError):
    """Erreur liée à la numérotation séquentielle."""
    pass


class ValidationError(BusinessError):
    """Erreur de validation des données (ex: ICE invalide)."""
    pass


class ImmutableInvoiceError(BusinessError):
    """Tentative de modification d'une facture validée."""
    pass

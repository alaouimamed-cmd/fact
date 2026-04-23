"""
Modèle Utilisateur avec RBAC (Role-Based Access Control)

Rôles implémentés:
- Administrateur: Accès complet au système
- Gestionnaire de stock: Produits, mouvements, inventaire
- Comptable: Factures, paiements, rapports financiers
- Vendeur/Caissier: Devis, factures clients, encaissements

Conformité:
- Séparation des tâches (SoD) pour prévention fraude
- Audit trail sur toutes les actions
"""

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class UserRole(models.TextChoices):
    """
    Rôles utilisateurs conformes aux besoins métier.
    
    Chaque rôle a des permissions spécifiques pour:
    - Respecter le principe du moindre privilège
    - Assurer la séparation des tâches comptables
    """
    ADMIN = 'admin', _('Administrateur')
    STOCK_MANAGER = 'stock_manager', _('Gestionnaire de Stock')
    ACCOUNTANT = 'accountant', _('Comptable')
    SALESPERSON = 'salesperson', _('Vendeur/Caissier')


class User(AbstractUser):
    """
    Modèle utilisateur personnalisé avec rôle et profil étendu.
    
    Champs obligatoires pour conformité marocaine:
    - Matricule CNSS (pour employés)
    - Téléphone professionnel
    """
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.SALESPERSON,
        verbose_name=_("Rôle")
    )
    
    phone = models.CharField(
        max_length=15,
        blank=True,
        verbose_name=_("Téléphone professionnel")
    )
    
    cnss_matricule = models.CharField(
        max_length=20,
        blank=True,
        verbose_name=_("Matricule CNSS")
    )
    
    is_stock_manager = models.BooleanField(default=False)
    is_accountant = models.BooleanField(default=False)
    is_salesperson = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = _("Utilisateur")
        verbose_name_plural = _("Utilisateurs")
        ordering = ['username']
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    @property
    def can_manage_stock(self):
        return self.role in [UserRole.ADMIN, UserRole.STOCK_MANAGER]
    
    @property
    def can_manage_invoices(self):
        return self.role in [
            UserRole.ADMIN, 
            UserRole.ACCOUNTANT, 
            UserRole.SALESPERSON
        ]
    
    @property
    def can_view_financial_reports(self):
        return self.role in [UserRole.ADMIN, UserRole.ACCOUNTANT]
    
    @property
    def can_administer_system(self):
        return self.role == UserRole.ADMIN

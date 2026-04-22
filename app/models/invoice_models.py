"""
Modèles SQLAlchemy pour la facturation conforme à la législation marocaine.

Conformité:
- Code Général des Impôts (champs obligatoires)
- Code de Commerce (archivage 10 ans)
- Loi CNDP 09-08 (protection des données)
"""
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey, 
    Boolean, Text, Enum as SQLEnum, Date
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import date
import enum

from app.core.database import Base


class DocumentType(str, enum.Enum):
    """Type de document commercial."""
    INVOICE = "FACTURE"
    CREDIT_NOTE = "AVOIR"


class DocumentStatus(str, enum.Enum):
    """Statut du document."""
    DRAFT = "BROUILLON"
    VALIDATED = "VALIDE"
    CANCELLED = "ANNULE"


class Company(Base):
    """
    Modèle d'entreprise (vendeur).
    
    Champs obligatoires selon le Code Général des Impôts marocain:
    - Raison sociale
    - Adresse
    - ICE (Identifiant Commun de l'Entreprise)
    - RC (Registre de Commerce)
    - IF (Identifiant Fiscal)
    - Patente
    """
    __tablename__ = "companies"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    address = Column(Text, nullable=False)
    ice = Column(String(15), unique=True, nullable=False, index=True)  # 15 chiffres
    rc = Column(String(50), nullable=False)
    if_number = Column(String(50), nullable=False)  # Identifiant Fiscal
    patente = Column(String(50), nullable=False)
    phone = Column(String(20))
    email = Column(String(100))
    bank_details = Column(Text)  # Coordonnées bancaires (RIB/IBAN)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relations
    invoices = relationship("Invoice", back_populates="company", cascade="all, delete-orphan")


class Customer(Base):
    """
    Modèle client (acheteur).
    
    Champs obligatoires:
    - Raison sociale ou nom complet (particulier)
    - Adresse
    - ICE (si assujetti TVA)
    - RC/IF (si applicable)
    """
    __tablename__ = "customers"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    address = Column(Text, nullable=False)
    ice = Column(String(15), nullable=True)  # Optionnel pour les particuliers
    rc = Column(String(50), nullable=True)
    if_number = Column(String(50), nullable=True)
    phone = Column(String(20))
    email = Column(String(100))
    is_individual = Column(Boolean, default=False)  # Particulier vs Entreprise
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relations
    invoices = relationship("Invoice", back_populates="customer")


class Invoice(Base):
    """
    Modèle de facture/avoir.
    
    Exigences légales:
    - Numérotation séquentielle unique et immuable
    - Dates d'émission et d'échéance
    - Totaux HT, TVA, TTC en MAD
    - Mentions légales obligatoires
    - Archivage 10 ans minimum
    """
    __tablename__ = "invoices"
    
    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String(50), unique=True, nullable=False, index=True)
    document_type = Column(SQLEnum(DocumentType), default=DocumentType.INVOICE)
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.DRAFT)
    
    # Références
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    
    # Dates
    issue_date = Column(Date, nullable=False, default=date.today)
    due_date = Column(Date, nullable=False)
    validated_at = Column(DateTime(timezone=True), nullable=True)
    
    # Totaux financiers (arrondis à 2 décimales)
    total_ht = Column(Float(10, 2), default=0.0)
    total_vat = Column(Float(10, 2), default=0.0)
    total_ttc = Column(Float(10, 2), default=0.0)
    
    # Informations complémentaires
    payment_terms = Column(Text, nullable=True)  # Conditions de paiement
    payment_mode = Column(String(50), nullable=True)  # Mode de paiement
    notes = Column(Text, nullable=True)  # Notes additionnelles
    
    # Référence facture originale (pour les avoirs)
    original_invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=True)
    
    # Audit & Conformité
    is_deleted = Column(Boolean, default=False)  # Soft delete (archivage)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relations
    company = relationship("Company", back_populates="invoices")
    customer = relationship("Customer", back_populates="invoices")
    lines = relationship("InvoiceLine", back_populates="invoice", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="invoice", cascade="all, delete-orphan")
    
    # Relation récursive pour les avoirs
    credit_notes = relationship("Invoice", backref="original_invoice", remote_side=[id])


class InvoiceLine(Base):
    """
    Ligne de facture.
    
    Chaque ligne contient:
    - Désignation du produit/service
    - Quantité
    - Prix unitaire HT
    - Taux de TVA applicable (0%, 7%, 10%, 14%, 20%)
    - Remise éventuelle
    """
    __tablename__ = "invoice_lines"
    
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    
    description = Column(Text, nullable=False)
    quantity = Column(Float(10, 3), nullable=False, default=1.0)
    unit_price_ht = Column(Float(10, 2), nullable=False)
    discount_percent = Column(Float(5, 2), default=0.0)  # Remise en %
    vat_rate = Column(Float(5, 2), nullable=False, default=20.0)  # Taux TVA
    
    # Totaux calculés par ligne
    total_ht = Column(Float(10, 2), nullable=False)
    total_vat = Column(Float(10, 2), nullable=False)
    total_ttc = Column(Float(10, 2), nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relations
    invoice = relationship("Invoice", back_populates="lines")


class AuditLog(Base):
    """
    Journal d'audit pour la traçabilité.
    
    Conforme aux exigences de:
    - Code de Commerce (traçabilité des opérations)
    - Loi CNDP 09-08 (traitement des données)
    """
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    
    action = Column(String(50), nullable=False)  # CREATE, VALIDATE, EXPORT, CANCEL
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    user = Column(String(100), nullable=True)  # Utilisateur ayant effectué l'action
    details = Column(Text, nullable=True)  # Détails de l'action
    
    # Relations
    invoice = relationship("Invoice", back_populates="audit_logs")

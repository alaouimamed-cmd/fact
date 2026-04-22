"""
Services métier pour la gestion des factures.

Conformité:
- Numérotation séquentielle immuable
- Calculs financiers arrondis à 2 décimales
- Journal d'audit complet
- Gestion des avoirs avec référence obligatoire
"""
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date, datetime
from typing import List, Optional, Tuple

from app.models.invoice_models import (
    Invoice, InvoiceLine, Company, Customer, AuditLog,
    DocumentType, DocumentStatus
)
from app.models.schemas import InvoiceCreate, InvoiceLineCreate
from app.services.exceptions import (
    BusinessError, InvoiceSequenceError, ValidationError, ImmutableInvoiceError
)


class InvoiceNumberGenerator:
    """
    Générateur de numéros de facture séquentiels.
    
    Format: 
    - Factures: FAC-YYYY-NNNN (ex: FAC-2026-0001)
    - Avoirs: AVO-YYYY-NNNN (ex: AVO-2026-0001)
    
    La numérotation est chronologique et immuable.
    """
    
    @staticmethod
    def generate_next_number(db: Session, doc_type: DocumentType) -> str:
        """
        Génère le prochain numéro de facture/avoir.
        
        Args:
            db: Session SQLAlchemy
            doc_type: Type de document (FACTURE ou AVOIR)
            
        Returns:
            str: Numéro de document généré
            
        Raises:
            InvoiceSequenceError: Si erreur de génération
        """
        prefix = "FAC" if doc_type == DocumentType.INVOICE else "AVO"
        year = date.today().year
        
        # Recherche du dernier numéro utilisé pour cette année et ce type
        last_invoice = db.query(Invoice).filter(
            Invoice.document_type == doc_type,
            Invoice.invoice_number.like(f"{prefix}-{year}-%")
        ).order_by(Invoice.id.desc()).first()
        
        if last_invoice:
            # Extraire le numéro séquentiel du dernier document
            try:
                last_seq = int(last_invoice.invoice_number.split("-")[-1])
                next_seq = last_seq + 1
            except (ValueError, IndexError) as e:
                raise InvoiceSequenceError(f"Erreur d'extraction du numéro: {e}")
        else:
            next_seq = 1
        
        return f"{prefix}-{year}-{next_seq:04d}"


class InvoiceCalculator:
    """
    Calculateur de totaux pour les factures.
    
    Gère les arrondis à 2 décimales conformes aux standards comptables.
    """
    
    @staticmethod
    def calculate_line_totals(line_data: InvoiceLineCreate) -> Tuple[float, float, float]:
        """
        Calcule les totaux HT, TVA et TTC pour une ligne.
        
        Args:
            line_data: Données de la ligne
            
        Returns:
            Tuple[float, float, float]: (total_ht, total_vat, total_ttc)
        """
        # Calcul du HT avec remise
        base_amount = line_data.quantity * line_data.unit_price_ht
        discount_amount = base_amount * (line_data.discount_percent / 100)
        total_ht = round(base_amount - discount_amount, 2)
        
        # Calcul de la TVA
        total_vat = round(total_ht * (line_data.vat_rate / 100), 2)
        
        # Calcul du TTC
        total_ttc = round(total_ht + total_vat, 2)
        
        return total_ht, total_vat, total_ttc
    
    @staticmethod
    def calculate_invoice_totals(lines: List[InvoiceLine]) -> Tuple[float, float, float]:
        """
        Calcule les totaux globaux d'une facture.
        
        Args:
            lines: Liste des lignes de facture
            
        Returns:
            Tuple[float, float, float]: (total_ht, total_vat, total_ttc)
        """
        total_ht = sum(float(line.total_ht) for line in lines)
        total_vat = sum(float(line.total_vat) for line in lines)
        total_ttc = sum(float(line.total_ttc) for line in lines)
        
        # Arrondi final pour éviter les écarts de centimes
        return round(total_ht, 2), round(total_vat, 2), round(total_ttc, 2)


class InvoiceService:
    """
    Service principal pour la gestion des factures.
    
    Responsabilités:
    - Création et validation des factures
    - Gestion des avoirs
    - Archivage et audit
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_invoice(self, invoice_data: InvoiceCreate, user: Optional[str] = None) -> Invoice:
        """
        Crée une nouvelle facture en mode brouillon.
        
        Args:
            invoice_data: Données de la facture
            user: Utilisateur créant la facture (pour l'audit)
            
        Returns:
            Invoice: Facture créée
            
        Raises:
            ValidationError: Si validation échoue
        """
        # Vérifier que l'entreprise et le client existent
        company = self.db.query(Company).filter(Company.id == invoice_data.company_id).first()
        if not company:
            raise ValidationError(f"Entreprise non trouvée: ID {invoice_data.company_id}")
        
        customer = self.db.query(Customer).filter(Customer.id == invoice_data.customer_id).first()
        if not customer:
            raise ValidationError(f"Client non trouvé: ID {invoice_data.customer_id}")
        
        # Générer un numéro provisoire (sera confirmé à la validation)
        temp_number = f"DRAFT-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Créer la facture
        invoice = Invoice(
            invoice_number=temp_number,
            document_type=invoice_data.document_type,
            status=DocumentStatus.DRAFT,
            company_id=invoice_data.company_id,
            customer_id=invoice_data.customer_id,
            issue_date=invoice_data.issue_date,
            due_date=invoice_data.due_date,
            payment_terms=invoice_data.payment_terms,
            payment_mode=invoice_data.payment_mode,
            notes=invoice_data.notes,
        )
        
        self.db.add(invoice)
        self.db.flush()  # Obtenir l'ID
        
        # Ajouter les lignes
        for line_data in invoice_data.lines:
            total_ht, total_vat, total_ttc = InvoiceCalculator.calculate_line_totals(line_data)
            
            line = InvoiceLine(
                invoice_id=invoice.id,
                description=line_data.description,
                quantity=line_data.quantity,
                unit_price_ht=line_data.unit_price_ht,
                discount_percent=line_data.discount_percent,
                vat_rate=line_data.vat_rate,
                total_ht=total_ht,
                total_vat=total_vat,
                total_ttc=total_ttc,
            )
            self.db.add(line)
        
        # Calculer les totaux
        self.db.flush()
        total_ht, total_vat, total_ttc = InvoiceCalculator.calculate_invoice_totals(invoice.lines)
        invoice.total_ht = total_ht
        invoice.total_vat = total_vat
        invoice.total_ttc = total_ttc
        
        # Log d'audit
        audit_log = AuditLog(
            invoice_id=invoice.id,
            action="CREATE",
            user=user,
            details=f"Création facture brouillon - {invoice_data.document_type.value}"
        )
        self.db.add(audit_log)
        
        self.db.commit()
        self.db.refresh(invoice)
        
        return invoice
    
    def validate_invoice(self, invoice_id: int, user: Optional[str] = None) -> Invoice:
        """
        Valide une facture (numérotation définitive, immuable).
        
        Args:
            invoice_id: ID de la facture
            user: Utilisateur validant la facture
            
        Returns:
            Invoice: Facture validée
            
        Raises:
            ValidationError: Si facture n'existe pas ou déjà validée
            ImmutableInvoiceError: Si tentative de modification
        """
        invoice = self.db.query(Invoice).filter(Invoice.id == invoice_id).first()
        
        if not invoice:
            raise ValidationError(f"Facture non trouvée: ID {invoice_id}")
        
        if invoice.status == DocumentStatus.VALIDATED:
            raise ImmutableInvoiceError("Facture déjà validée - impossible de modifier")
        
        if invoice.status == DocumentStatus.CANCELLED:
            raise ImmutableInvoiceError("Facture annulée - impossible de valider")
        
        # Vérifier qu'il y a au moins une ligne
        if not invoice.lines:
            raise ValidationError("Facture sans lignes - impossible de valider")
        
        # Générer le numéro définitif
        new_number = InvoiceNumberGenerator.generate_next_number(self.db, invoice.document_type)
        
        # Vérifier l'unicité du numéro
        existing = self.db.query(Invoice).filter(
            Invoice.invoice_number == new_number,
            Invoice.id != invoice_id
        ).first()
        
        if existing:
            raise InvoiceSequenceError(f"Numéro déjà utilisé: {new_number}")
        
        # Mettre à jour la facture
        invoice.invoice_number = new_number
        invoice.status = DocumentStatus.VALIDATED
        invoice.validated_at = datetime.now()
        
        # Recalculer les totaux (sécurité)
        total_ht, total_vat, total_ttc = InvoiceCalculator.calculate_invoice_totals(invoice.lines)
        invoice.total_ht = total_ht
        invoice.total_vat = total_vat
        invoice.total_ttc = total_ttc
        
        # Log d'audit
        audit_log = AuditLog(
            invoice_id=invoice.id,
            action="VALIDATE",
            user=user,
            details=f"Validation facture - Numéro: {new_number}"
        )
        self.db.add(audit_log)
        
        self.db.commit()
        self.db.refresh(invoice)
        
        return invoice
    
    def cancel_invoice(self, invoice_id: int, user: Optional[str] = None) -> Invoice:
        """
        Annule une facture (soft delete, garde l'historique).
        
        Args:
            invoice_id: ID de la facture
            user: Utilisateur annulant la facture
            
        Returns:
            Invoice: Facture annulée
            
        Raises:
            ValidationError: Si facture n'existe pas ou déjà annulée
            ImmutableInvoiceError: Si facture en brouillon
        """
        invoice = self.db.query(Invoice).filter(Invoice.id == invoice_id).first()
        
        if not invoice:
            raise ValidationError(f"Facture non trouvée: ID {invoice_id}")
        
        if invoice.status == DocumentStatus.CANCELLED:
            raise ValidationError("Facture déjà annulée")
        
        if invoice.status == DocumentStatus.DRAFT:
            # Pour un brouillon, on peut supprimer complètement
            # Mais pour traçabilité, on préfère annuler
            pass
        
        # Marquer comme supprimé (soft delete)
        invoice.is_deleted = True
        invoice.status = DocumentStatus.CANCELLED
        
        # Log d'audit
        audit_log = AuditLog(
            invoice_id=invoice.id,
            action="CANCEL",
            user=user,
            details="Annulation facture"
        )
        self.db.add(audit_log)
        
        self.db.commit()
        self.db.refresh(invoice)
        
        return invoice
    
    def create_credit_note(
        self, 
        original_invoice_id: int,
        reason: str,
        user: Optional[str] = None
    ) -> Invoice:
        """
        Crée un avoir (note de crédit) lié à une facture originale.
        
        Args:
            original_invoice_id: ID de la facture originale
            reason: Motif de l'avoir
            user: Utilisateur créant l'avoir
            
        Returns:
            Invoice: Avoir créé
            
        Raises:
            ValidationError: Si facture originale non trouvée ou non validée
        """
        original = self.db.query(Invoice).filter(Invoice.id == original_invoice_id).first()
        
        if not original:
            raise ValidationError(f"Facture originale non trouvée: ID {original_invoice_id}")
        
        if original.status != DocumentStatus.VALIDATED:
            raise ValidationError("Seules les factures validées peuvent générer un avoir")
        
        # Créer l'avoir avec les mêmes lignes mais montants négatifs
        credit_lines = []
        for line in original.lines:
            credit_lines.append(InvoiceLineCreate(
                description=f"Avoir - {line.description} ({reason})",
                quantity=line.quantity,
                unit_price_ht=abs(float(line.unit_price_ht)) * -1,  # Négatif pour l'avoir
                discount_percent=float(line.discount_percent),
                vat_rate=float(line.vat_rate),
            ))
        
        credit_data = InvoiceCreate(
            document_type=DocumentType.CREDIT_NOTE,
            issue_date=date.today(),
            due_date=date.today(),
            company_id=original.company_id,
            customer_id=original.customer_id,
            lines=credit_lines,
            payment_terms=None,
            payment_mode=None,
            notes=f"Avoir sur facture {original.invoice_number} - Motif: {reason}",
        )
        
        # Créer l'avoir
        credit_note = self.create_invoice(credit_data, user)
        credit_note.original_invoice_id = original_invoice_id
        
        # Log d'audit spécifique
        audit_log = AuditLog(
            invoice_id=credit_note.id,
            action="CREATE_CREDIT",
            user=user,
            details=f"Avoir créé pour facture {original.invoice_number} - Motif: {reason}"
        )
        self.db.add(audit_log)
        
        self.db.commit()
        self.db.refresh(credit_note)
        
        return credit_note
    
    def get_invoice(self, invoice_id: int) -> Optional[Invoice]:
        """Récupère une facture par son ID."""
        return self.db.query(Invoice).filter(Invoice.id == invoice_id).first()
    
    def get_invoices(
        self,
        skip: int = 0,
        limit: int = 100,
        status: Optional[DocumentStatus] = None,
        doc_type: Optional[DocumentType] = None,
    ) -> List[Invoice]:
        """
        Récupère une liste de factures avec filtres.
        
        Args:
            skip: Nombre d'éléments à ignorer
            limit: Nombre maximum d'éléments
            status: Filtre par statut
            doc_type: Filtre par type
            
        Returns:
            List[Invoice]: Liste des factures
        """
        query = self.db.query(Invoice).filter(Invoice.is_deleted == False)
        
        if status:
            query = query.filter(Invoice.status == status)
        
        if doc_type:
            query = query.filter(Invoice.document_type == doc_type)
        
        return query.order_by(Invoice.created_at.desc()).offset(skip).limit(limit).all()
    
    def log_action(self, invoice_id: int, action: str, user: Optional[str], details: str):
        """
        Enregistre une action dans le journal d'audit.
        
        Args:
            invoice_id: ID de la facture
            action: Type d'action
            user: Utilisateur
            details: Détails de l'action
        """
        audit_log = AuditLog(
            invoice_id=invoice_id,
            action=action,
            user=user,
            details=details
        )
        self.db.add(audit_log)
        self.db.commit()

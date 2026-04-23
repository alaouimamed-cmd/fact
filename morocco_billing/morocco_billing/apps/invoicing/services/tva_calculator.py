"""
Calculateur TVA conforme au Code Général des Impôts marocain

Taux légaux (Loi n° 30-85):
- 20%: Taux normal (défaut)
- 10%: Produits alimentaires, médicaments, transport voyageurs, hôtellerie
- 7%: Certains produits de première nécessité, eau, électricité
- 0%: Exportations, opérations exonérées

Références légales:
- CGI Article 91 à 102 (TVA)
- Circulaires DGI d'application
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Tuple
from dataclasses import dataclass


@dataclass
class TvaLine:
    """Ligne de calcul TVA."""
    description: str
    amount_ht: Decimal
    tva_rate: Decimal
    amount_tva: Decimal
    amount_ttc: Decimal


class TvaCalculator:
    """
    Calculateur TVA avec traçabilité complète.
    
    Pour conformité DGI, chaque facture doit montrer:
    - Détail par taux de TVA
    - Total HT par taux
    - Montant TVA par taux
    - Total TTC global
    """
    
    # Taux légaux Maroc
    LEGAL_RATES = {
        'normal': Decimal('20.0'),
        'reduced_1': Decimal('10.0'),
        'reduced_2': Decimal('7.0'),
        'zero': Decimal('0.0'),
    }
    
    @classmethod
    def calculate_tva(cls, amount_ht: Decimal, rate: Decimal) -> Decimal:
        """
        Calculer le montant TVA pour un montant HT donné.
        
        Arrondi légal: 2 décimales (dirhams et centimes)
        Mode d'arrondi: ROUND_HALF_UP (arrondi commercial)
        """
        if not isinstance(amount_ht, Decimal):
            amount_ht = Decimal(str(amount_ht))
        if not isinstance(rate, Decimal):
            rate = Decimal(str(rate))
        
        amount_tva = (amount_ht * rate / Decimal('100'))
        
        # Arrondi légal à 2 décimales
        return amount_tva.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    
    @classmethod
    def calculate_ttc(cls, amount_ht: Decimal, rate: Decimal) -> Decimal:
        """Calculer le montant TTC (HT + TVA)."""
        tva = cls.calculate_tva(amount_ht, rate)
        return amount_ht + tva
    
    @classmethod
    def extract_ht_from_ttc(cls, amount_ttc: Decimal, rate: Decimal) -> Tuple[Decimal, Decimal]:
        """
        Extraire le montant HT et TVA d'un montant TTC.
        
        Utile pour les factures fournisseurs ou avoirs.
        Formule: HT = TTC / (1 + taux/100)
        """
        if not isinstance(amount_ttc, Decimal):
            amount_ttc = Decimal(str(amount_ttc))
        if not isinstance(rate, Decimal):
            rate = Decimal(str(rate))
        
        coefficient = Decimal('1') + (rate / Decimal('100'))
        amount_ht = (amount_ttc / coefficient).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        amount_tva = amount_ttc - amount_ht
        
        return amount_ht, amount_tva
    
    @classmethod
    def calculate_invoice_totals(cls, lines: List[TvaLine]) -> Dict[str, Decimal]:
        """
        Calculer les totaux d'une facture avec détail par taux.
        
        Retourne:
        - Total HT global
        - Total TVA par taux
        - Total TTC global
        - Détail par taux pour affichage sur facture
        """
        totals = {
            'subtotal_ht': Decimal('0.00'),
            'tva_by_rate': {},  # {taux: montant_tva}
            'total_tva': Decimal('0.00'),
            'total_ttc': Decimal('0.00'),
        }
        
        for line in lines:
            totals['subtotal_ht'] += line.amount_ht
            
            rate_key = str(line.tva_rate)
            if rate_key not in totals['tva_by_rate']:
                totals['tva_by_rate'][rate_key] = Decimal('0.00')
            
            totals['tva_by_rate'][rate_key] += line.amount_tva
            totals['total_ttc'] += line.amount_ttc
        
        # Total TVA global
        totals['total_tva'] = sum(totals['tva_by_rate'].values())
        
        # Vérification cohérence
        expected_ttc = totals['subtotal_ht'] + totals['total_tva']
        if abs(expected_ttc - totals['total_ttc']) > Decimal('0.01'):
            raise ValueError(
                f"Incohérence de calcul: HT={totals['subtotal_ht']} + "
                f"TVA={totals['total_tva']} ≠ TTC={totals['total_ttc']}"
            )
        
        return totals
    
    @classmethod
    def get_legal_rate_name(cls, rate: Decimal) -> str:
        """Retourner le nom légal du taux de TVA."""
        rate_str = str(rate)
        mapping = {
            '20.0': 'Taux normal (20%)',
            '10.0': 'Taux réduit 1 (10%)',
            '7.0': 'Taux réduit 2 (7%)',
            '0.0': 'Exonéré (0%)',
        }
        return mapping.get(rate_str, f'Taux personnalisé ({rate}%)')
    
    @classmethod
    def validate_rate(cls, rate: Decimal) -> bool:
        """Vérifier si un taux est légal au Maroc."""
        return rate in cls.LEGAL_RATES.values()

"""
Configuration de l'application et paramètres globaux.
Conforme aux exigences de la DGI et CNDP marocaines.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import List


class Settings(BaseSettings):
    """
    Paramètres de configuration de l'application.
    
    Attributes:
        APP_NAME: Nom de l'application
        DATABASE_URL: URL de connexion à la base de données
        VAT_RATES: Taux de TVA autorisés au Maroc
        ARCHIVE_YEARS: Durée légale d'archivage (10 ans minimum)
    """
    
    # Application
    APP_NAME: str = "Facturation Maroc - Conformité DGI/CNDP"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Base de données
    DATABASE_URL: str = "sqlite:///./data/facturation.db"
    
    # Entreprise par défaut (à personnaliser via .env)
    DEFAULT_COMPANY_NAME: str = "Ma Société SARL"
    DEFAULT_COMPANY_ADDRESS: str = "123 Avenue Hassan II, Casablanca"
    DEFAULT_COMPANY_ICE: str = ""
    DEFAULT_COMPANY_RC: str = ""
    DEFAULT_COMPANY_IF: str = ""
    DEFAULT_COMPANY_PATENTE: str = ""
    DEFAULT_COMPANY_PHONE: str = "+212 5 22 00 00 00"
    DEFAULT_COMPANY_EMAIL: str = "contact@masociete.ma"
    
    # Taux TVA autorisés au Maroc (Code Général des Impôts)
    VAT_RATES: List[float] = [0.0, 7.0, 10.0, 14.0, 20.0]
    
    # Devise
    CURRENCY: str = "MAD"
    
    # Archivage légal (10 ans minimum - Code de Commerce)
    ARCHIVE_YEARS: int = 10
    
    # Sécurité
    SECRET_KEY: str = "change-me-in-production"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    Retourne les paramètres de configuration (singleton).
    
    Returns:
        Settings: Instance des paramètres de configuration
    """
    return Settings()

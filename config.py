"""
Configuración de la aplicación OCR para facturas de Celsia
"""
import os
from typing import List
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

class Config:
    # Configuración de la aplicación
    APP_NAME: str = os.getenv("APP_NAME", "Celsia OCR Backend")
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
    HOST: str = os.getenv("HOST", "localhost")
    PORT: int = int(os.getenv("PORT", "8000"))
    
    # Configuración de OCR
    OCR_LANGUAGES: List[str] = ["es", "en"]  # Español e inglés
    OCR_GPU: bool = os.getenv("OCR_GPU", "False").lower() == "true"
    OCR_VERBOSE: bool = os.getenv("OCR_VERBOSE", "False").lower() == "true"
    
    # Configuración de archivos
    MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", "10485760"))  # 10MB
    ALLOWED_EXTENSIONS: List[str] = ["jpg", "jpeg", "png", "pdf", "tiff", "bmp"]
    
    # Directorio para archivos temporales
    TEMP_DIR: str = os.getenv("TEMP_DIR", "./temp")
    
    @classmethod
    def create_temp_dir(cls):
        """Crear directorio temporal si no existe"""
        if not os.path.exists(cls.TEMP_DIR):
            os.makedirs(cls.TEMP_DIR)

config = Config()
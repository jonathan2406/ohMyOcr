"""
Aplicación principal FastAPI para OCR de facturas de Celsia
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import uvicorn

from app.api.routes import router, initialize_services
from config import config

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('ocr_service.log')
    ]
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestionar el ciclo de vida de la aplicación"""
    # Startup
    logger.info("Iniciando aplicación OCR para facturas de Celsia...")
    try:
        # Crear directorio temporal
        config.create_temp_dir()
        
        # Inicializar servicios
        initialize_services()
        
        logger.info("Aplicación iniciada correctamente")
        yield
        
    except Exception as e:
        logger.error(f"Error durante el startup: {str(e)}")
        raise
    
    # Shutdown
    logger.info("Cerrando aplicación...")


# Crear aplicación FastAPI
app = FastAPI(
    title=config.APP_NAME,
    version=config.APP_VERSION,
    description="Backend para extracción de datos de facturas de Celsia usando OCR",
    docs_url="/docs" if config.DEBUG else None,
    redoc_url="/redoc" if config.DEBUG else None,
    lifespan=lifespan
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar dominios específicos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir rutas
app.include_router(router, prefix="/api/v1")


@app.get("/")
async def root():
    """Endpoint raíz"""
    return {
        "message": f"Bienvenido a {config.APP_NAME}",
        "version": config.APP_VERSION,
        "docs": "/docs" if config.DEBUG else "Documentación no disponible en producción",
        "status": "running"
    }


@app.get("/status")
async def status():
    """Endpoint de estado básico"""
    return {
        "app": config.APP_NAME,
        "version": config.APP_VERSION,
        "status": "healthy"
    }


if __name__ == "__main__":
    logger.info(f"Iniciando servidor en {config.HOST}:{config.PORT}")
    uvicorn.run(
        "main:app",
        host=config.HOST,
        port=config.PORT,
        reload=config.DEBUG,
        log_level="info"
    )
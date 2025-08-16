"""
Rutas de la API para el servicio OCR de facturas de Celsia
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, status
from fastapi.responses import JSONResponse
import logging
import time
from typing import List, Optional
import io
from PIL import Image

from ..models import (
    CelsiaOCRResponse, 
    OCRResponse, 
    HealthResponse, 
    FileUploadResponse
)
from ..services.ocr_service import OCRService
from ..services.celsia_parser import CelsiaParser
from config import config

logger = logging.getLogger(__name__)

# Router principal
router = APIRouter()

# Instancias globales de servicios (se inicializarán al startup)
ocr_service: Optional[OCRService] = None
celsia_parser: Optional[CelsiaParser] = None


def get_ocr_service() -> OCRService:
    """Dependency para obtener el servicio OCR"""
    global ocr_service
    if ocr_service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Servicio OCR no disponible. Verifique la configuración."
        )
    return ocr_service


def get_celsia_parser() -> CelsiaParser:
    """Dependency para obtener el parser de Celsia"""
    global celsia_parser
    if celsia_parser is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Parser de Celsia no disponible. Verifique la configuración."
        )
    return celsia_parser


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Endpoint de salud del servicio
    """
    try:
        ocr_ready = ocr_service is not None and ocr_service.is_ready()
        
        return HealthResponse(
            status="healthy" if ocr_ready else "degraded",
            app_name=config.APP_NAME,
            version=config.APP_VERSION,
            ocr_ready=ocr_ready
        )
    except Exception as e:
        logger.error(f"Error en health check: {str(e)}")
        return HealthResponse(
            status="unhealthy",
            app_name=config.APP_NAME,
            version=config.APP_VERSION,
            ocr_ready=False
        )


@router.post("/ocr/basic", response_model=OCRResponse)
async def basic_ocr(
    file: UploadFile = File(...),
    preprocess: bool = True,
    ocr_svc: OCRService = Depends(get_ocr_service)
):
    """
    Endpoint para OCR básico de cualquier imagen
    
    Args:
        file: Archivo de imagen subido
        preprocess: Si aplicar preprocesamiento a la imagen
        ocr_svc: Servicio OCR (dependency injection)
    
    Returns:
        OCRResponse: Resultado del procesamiento OCR básico
    """
    try:
        # Validar archivo
        validation_result = await _validate_uploaded_file(file)
        if not validation_result.success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=validation_result.message
            )
        
        # Leer contenido del archivo
        file_content = await file.read()
        
        # Procesar con OCR
        logger.info(f"Procesando archivo {file.filename} con OCR básico")
        result = ocr_svc.extract_text_from_image(file_content, preprocess=preprocess)
        
        if result.success:
            logger.info(f"OCR básico completado para {file.filename}")
        else:
            logger.warning(f"OCR básico falló para {file.filename}: {result.message}")
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inesperado en OCR básico: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.post("/ocr/celsia", response_model=CelsiaOCRResponse)
async def celsia_invoice_ocr(
    file: UploadFile = File(...),
    parser: CelsiaParser = Depends(get_celsia_parser)
):
    """
    Endpoint especializado para procesar facturas de Celsia
    
    Args:
        file: Archivo de imagen de la factura de Celsia
        parser: Parser de Celsia (dependency injection)
    
    Returns:
        CelsiaOCRResponse: Datos estructurados de la factura de Celsia
    """
    try:
        # Validar archivo
        validation_result = await _validate_uploaded_file(file)
        if not validation_result.success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=validation_result.message
            )
        
        # Leer contenido del archivo
        file_content = await file.read()
        
        # Procesar factura de Celsia
        logger.info(f"Procesando factura de Celsia: {file.filename}")
        result = parser.parse_celsia_invoice(file_content)
        
        if result.success:
            logger.info(f"Factura de Celsia procesada exitosamente: {file.filename}")
            logger.info(f"Confianza: {result.confidence_score:.3f}")
        else:
            logger.warning(f"Error procesando factura de Celsia {file.filename}: {result.message}")
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inesperado procesando factura de Celsia: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.post("/ocr/batch", response_model=List[OCRResponse])
async def batch_ocr(
    files: List[UploadFile] = File(...),
    preprocess: bool = True,
    ocr_svc: OCRService = Depends(get_ocr_service)
):
    """
    Endpoint para procesamiento OCR en lote
    
    Args:
        files: Lista de archivos de imagen
        preprocess: Si aplicar preprocesamiento a las imágenes
        ocr_svc: Servicio OCR (dependency injection)
    
    Returns:
        List[OCRResponse]: Lista de resultados OCR
    """
    try:
        # Validar número de archivos
        if len(files) > 10:  # Límite de archivos por lote
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Máximo 10 archivos por lote"
            )
        
        results = []
        
        for file in files:
            try:
                # Validar cada archivo
                validation_result = await _validate_uploaded_file(file)
                if not validation_result.success:
                    # Agregar resultado de error para este archivo
                    results.append(OCRResponse(
                        success=False,
                        text_detections=[],
                        full_text="",
                        processing_time=0.0,
                        message=f"Error en {file.filename}: {validation_result.message}"
                    ))
                    continue
                
                # Procesar archivo
                file_content = await file.read()
                result = ocr_svc.extract_text_from_image(file_content, preprocess=preprocess)
                result.message = f"Archivo: {file.filename} - {result.message}"
                results.append(result)
                
            except Exception as e:
                logger.error(f"Error procesando archivo {file.filename}: {str(e)}")
                results.append(OCRResponse(
                    success=False,
                    text_detections=[],
                    full_text="",
                    processing_time=0.0,
                    message=f"Error en {file.filename}: {str(e)}"
                ))
        
        logger.info(f"Procesamiento en lote completado: {len(files)} archivos")
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inesperado en procesamiento en lote: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.post("/ocr/celsia/batch", response_model=List[CelsiaOCRResponse])
async def batch_celsia_ocr(
    files: List[UploadFile] = File(...),
    parser: CelsiaParser = Depends(get_celsia_parser)
):
    """
    Endpoint para procesamiento en lote de facturas de Celsia
    
    Args:
        files: Lista de archivos de facturas de Celsia
        parser: Parser de Celsia (dependency injection)
    
    Returns:
        List[CelsiaOCRResponse]: Lista de resultados de facturas procesadas
    """
    try:
        # Validar número de archivos
        if len(files) > 5:  # Límite menor para facturas por la complejidad
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Máximo 5 facturas por lote"
            )
        
        results = []
        
        for file in files:
            try:
                # Validar cada archivo
                validation_result = await _validate_uploaded_file(file)
                if not validation_result.success:
                    # Crear respuesta de error
                    error_response = CelsiaOCRResponse(
                        success=False,
                        invoice_data=None,
                        raw_ocr=OCRResponse(
                            success=False,
                            text_detections=[],
                            full_text="",
                            processing_time=0.0,
                            message=validation_result.message
                        ),
                        confidence_score=0.0,
                        processing_time=0.0,
                        message=f"Error en {file.filename}: {validation_result.message}"
                    )
                    results.append(error_response)
                    continue
                
                # Procesar factura
                file_content = await file.read()
                result = parser.parse_celsia_invoice(file_content)
                result.message = f"Archivo: {file.filename} - {result.message}"
                results.append(result)
                
            except Exception as e:
                logger.error(f"Error procesando factura {file.filename}: {str(e)}")
                error_response = CelsiaOCRResponse(
                    success=False,
                    invoice_data=None,
                    raw_ocr=OCRResponse(
                        success=False,
                        text_detections=[],
                        full_text="",
                        processing_time=0.0,
                        message=str(e)
                    ),
                    confidence_score=0.0,
                    processing_time=0.0,
                    message=f"Error en {file.filename}: {str(e)}"
                )
                results.append(error_response)
        
        logger.info(f"Procesamiento en lote de Celsia completado: {len(files)} facturas")
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inesperado en lote de facturas Celsia: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno del servidor: {str(e)}"
        )


async def _validate_uploaded_file(file: UploadFile) -> FileUploadResponse:
    """
    Validar archivo subido
    
    Args:
        file: Archivo subido
    
    Returns:
        FileUploadResponse: Resultado de la validación
    """
    try:
        # Verificar que se proporcionó un archivo
        if not file or not file.filename:
            return FileUploadResponse(
                success=False,
                filename="",
                file_size=0,
                file_type="",
                message="No se proporcionó archivo"
            )
        
        # Verificar extensión
        file_extension = file.filename.split('.')[-1].lower()
        if file_extension not in config.ALLOWED_EXTENSIONS:
            return FileUploadResponse(
                success=False,
                filename=file.filename,
                file_size=0,
                file_type=file_extension,
                message=f"Extensión no permitida. Permitidas: {', '.join(config.ALLOWED_EXTENSIONS)}"
            )
        
        # Verificar tamaño (aproximado)
        file_content = await file.read()
        file_size = len(file_content)
        await file.seek(0)  # Resetear posición del archivo
        
        if file_size > config.MAX_FILE_SIZE:
            return FileUploadResponse(
                success=False,
                filename=file.filename,
                file_size=file_size,
                file_type=file_extension,
                message=f"Archivo muy grande. Máximo: {config.MAX_FILE_SIZE // (1024*1024)}MB"
            )
        
        # Validar que es una imagen válida
        try:
            await file.seek(0)
            file_bytes = await file.read()
            await file.seek(0)
            
            image = Image.open(io.BytesIO(file_bytes))
            image.verify()  # Verificar que es una imagen válida
            
        except Exception as e:
            return FileUploadResponse(
                success=False,
                filename=file.filename,
                file_size=file_size,
                file_type=file_extension,
                message=f"Archivo no es una imagen válida: {str(e)}"
            )
        
        return FileUploadResponse(
            success=True,
            filename=file.filename,
            file_size=file_size,
            file_type=file_extension,
            message="Archivo válido"
        )
        
    except Exception as e:
        logger.error(f"Error validando archivo: {str(e)}")
        return FileUploadResponse(
            success=False,
            filename=file.filename if file and file.filename else "",
            file_size=0,
            file_type="",
            message=f"Error en validación: {str(e)}"
        )


def initialize_services():
    """Inicializar servicios globales"""
    global ocr_service, celsia_parser
    
    try:
        logger.info("Inicializando servicios...")
        
        # Inicializar servicio OCR
        ocr_service = OCRService()
        
        # Inicializar parser de Celsia
        celsia_parser = CelsiaParser(ocr_service)
        
        logger.info("Servicios inicializados correctamente")
        
    except Exception as e:
        logger.error(f"Error inicializando servicios: {str(e)}")
        raise
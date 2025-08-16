"""
Modelos de datos para el procesamiento OCR de facturas de Celsia
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class BoundingBox(BaseModel):
    """Coordenadas de un cuadro delimitador"""
    x1: float = Field(..., description="Coordenada X superior izquierda")
    y1: float = Field(..., description="Coordenada Y superior izquierda")
    x2: float = Field(..., description="Coordenada X inferior derecha")
    y2: float = Field(..., description="Coordenada Y inferior derecha")


class TextDetection(BaseModel):
    """Resultado de detección de texto individual"""
    text: str = Field(..., description="Texto detectado")
    confidence: float = Field(..., description="Nivel de confianza (0-1)")
    bbox: BoundingBox = Field(..., description="Cuadro delimitador del texto")


class OCRResponse(BaseModel):
    """Respuesta del procesamiento OCR básico"""
    success: bool = Field(..., description="Si el procesamiento fue exitoso")
    text_detections: List[TextDetection] = Field(default=[], description="Lista de textos detectados")
    full_text: str = Field(default="", description="Texto completo extraído")
    processing_time: float = Field(..., description="Tiempo de procesamiento en segundos")
    message: Optional[str] = Field(None, description="Mensaje adicional o error")


class CelsiaInvoiceData(BaseModel):
    """Datos estructurados de una factura de Celsia"""
    # Información del cliente
    nombre_cliente: Optional[str] = Field(None, description="Nombre del cliente")
    direccion: Optional[str] = Field(None, description="Dirección de servicio")
    codigo_cliente: Optional[str] = Field(None, description="Código del cliente")
    numero_cuenta: Optional[str] = Field(None, description="Número de cuenta")
    
    # Información de la factura
    numero_factura: Optional[str] = Field(None, description="Número de factura")
    fecha_emision: Optional[str] = Field(None, description="Fecha de emisión")
    fecha_vencimiento: Optional[str] = Field(None, description="Fecha de vencimiento")
    periodo_facturado: Optional[str] = Field(None, description="Período facturado")
    
    # Consumo eléctrico
    consumo_kwh: Optional[float] = Field(None, description="Consumo en kWh")
    lectura_anterior: Optional[float] = Field(None, description="Lectura anterior")
    lectura_actual: Optional[float] = Field(None, description="Lectura actual")
    
    # Montos
    valor_consumo: Optional[float] = Field(None, description="Valor del consumo")
    cargo_fijo: Optional[float] = Field(None, description="Cargo fijo")
    subsidios_contribuciones: Optional[float] = Field(None, description="Subsidios o contribuciones")
    total_pagar: Optional[float] = Field(None, description="Total a pagar")
    
    # Otros datos
    estrato: Optional[str] = Field(None, description="Estrato socioeconómico")
    tipo_uso: Optional[str] = Field(None, description="Tipo de uso (residencial/comercial)")


class CelsiaOCRResponse(BaseModel):
    """Respuesta del procesamiento OCR específico para facturas de Celsia"""
    success: bool = Field(..., description="Si el procesamiento fue exitoso")
    invoice_data: Optional[CelsiaInvoiceData] = Field(None, description="Datos estructurados de la factura")
    raw_ocr: OCRResponse = Field(..., description="Resultado OCR en bruto")
    confidence_score: float = Field(..., description="Puntaje de confianza general (0-1)")
    processing_time: float = Field(..., description="Tiempo total de procesamiento")
    message: Optional[str] = Field(None, description="Mensaje adicional o error")


class FileUploadResponse(BaseModel):
    """Respuesta para carga de archivos"""
    success: bool = Field(..., description="Si la carga fue exitosa")
    filename: str = Field(..., description="Nombre del archivo")
    file_size: int = Field(..., description="Tamaño del archivo en bytes")
    file_type: str = Field(..., description="Tipo de archivo")
    message: Optional[str] = Field(None, description="Mensaje adicional o error")


class HealthResponse(BaseModel):
    """Respuesta del endpoint de salud"""
    status: str = Field(..., description="Estado del servicio")
    app_name: str = Field(..., description="Nombre de la aplicación")
    version: str = Field(..., description="Versión de la aplicación")
    timestamp: datetime = Field(default_factory=datetime.now, description="Timestamp de la respuesta")
    ocr_ready: bool = Field(..., description="Si el motor OCR está listo")
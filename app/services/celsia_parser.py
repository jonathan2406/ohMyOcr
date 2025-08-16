"""
Parser específico para facturas de Celsia
"""
import re
import logging
from typing import Optional, Dict, List, Tuple
from datetime import datetime

from ..models import CelsiaInvoiceData, OCRResponse, CelsiaOCRResponse
from .ocr_service import OCRService

logger = logging.getLogger(__name__)


class CelsiaParser:
    """Parser especializado para extraer datos de facturas de Celsia"""
    
    def __init__(self, ocr_service: OCRService):
        """
        Inicializar el parser de Celsia
        
        Args:
            ocr_service: Instancia del servicio OCR
        """
        self.ocr_service = ocr_service
        self._setup_patterns()
    
    def _setup_patterns(self):
        """Configurar patrones de expresiones regulares para diferentes campos"""
        
        # Patrones para números de factura
        self.factura_patterns = [
            r'(?i)(?:factura|invoice|fact\.?)\s*(?:n[úu]mero|no\.?|#)?\s*:?\s*([A-Z0-9\-]{6,15})',
            r'(?i)(?:número|numero)\s+de\s+factura\s*:?\s*([A-Z0-9\-]{6,15})',
            r'(?i)factura\s+([A-Z0-9\-]{6,15})',
            r'\b([A-Z]{2,3}\d{6,12})\b'  # Patrón genérico para facturas tipo AB123456789
        ]
        
        # Patrones para fechas
        self.fecha_patterns = [
            r'(?i)(?:fecha\s+de\s+)?(?:emisión|emision|expedición|expedicion)\s*:?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
            r'(?i)(?:fecha\s+de\s+)?vencimiento\s*:?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
            r'(?i)periodo\s+facturado\s*:?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})\s*(?:al|a)\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
            r'\b(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})\b'
        ]
        
        # Patrones para montos monetarios
        self.monto_patterns = [
            r'(?i)total\s+a\s+pagar\s*:?\s*\$?\s*([\d,\.]+)',
            r'(?i)valor\s+del?\s+consumo\s*:?\s*\$?\s*([\d,\.]+)',
            r'(?i)cargo\s+fijo\s*:?\s*\$?\s*([\d,\.]+)',
            r'(?i)subsidio[s]?\s*:?\s*\$?\s*([\d,\.]+)',
            r'(?i)contribuci[óo]n[es]?\s*:?\s*\$?\s*([\d,\.]+)',
            r'\$\s*([\d,\.]+)'  # Patrón genérico para montos con $
        ]
        
        # Patrones para consumo eléctrico
        self.consumo_patterns = [
            r'(?i)consumo\s*:?\s*(\d+(?:\.\d+)?)\s*kwh',
            r'(?i)energia\s+consumida\s*:?\s*(\d+(?:\.\d+)?)\s*kwh',
            r'(?i)lectura\s+anterior\s*:?\s*(\d+(?:\.\d+)?)',
            r'(?i)lectura\s+actual\s*:?\s*(\d+(?:\.\d+)?)',
            r'\b(\d+(?:\.\d+)?)\s*kwh\b'
        ]
        
        # Patrones para información del cliente
        self.cliente_patterns = [
            r'(?i)(?:nombre|cliente)\s*:?\s*([A-ZÁÉÍÓÚÑ][a-záéíóúñ\s]+)',
            r'(?i)direcci[óo]n\s*:?\s*([A-Za-z0-9\s\#\-\,\.]+)',
            r'(?i)c[óo]digo\s+cliente\s*:?\s*(\d+)',
            r'(?i)n[úu]mero\s+de\s+cuenta\s*:?\s*([A-Z0-9\-]+)',
            r'(?i)estrato\s*:?\s*(\d)'
        ]
        
        # Patrones para tipo de uso
        self.uso_patterns = [
            r'(?i)(residencial|comercial|industrial)',
            r'(?i)uso\s*:?\s*(residencial|comercial|industrial)'
        ]
    
    def parse_celsia_invoice(self, image_data) -> CelsiaOCRResponse:
        """
        Procesar una factura de Celsia completa
        
        Args:
            image_data: Datos de la imagen (bytes, numpy array, o ruta)
            
        Returns:
            CelsiaOCRResponse: Datos estructurados de la factura
        """
        start_time = datetime.now()
        
        try:
            # Ejecutar OCR básico
            logger.info("Iniciando procesamiento OCR para factura de Celsia")
            ocr_result = self.ocr_service.extract_text_from_image(image_data, preprocess=True)
            
            if not ocr_result.success:
                return CelsiaOCRResponse(
                    success=False,
                    invoice_data=None,
                    raw_ocr=ocr_result,
                    confidence_score=0.0,
                    processing_time=(datetime.now() - start_time).total_seconds(),
                    message=f"Error en OCR: {ocr_result.message}"
                )
            
            # Parsear datos específicos de Celsia
            logger.info("Extrayendo datos estructurados de la factura")
            invoice_data = self._extract_celsia_data(ocr_result.full_text, ocr_result.text_detections)
            
            # Calcular puntuación de confianza
            confidence_score = self._calculate_confidence_score(invoice_data, ocr_result)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            logger.info(f"Procesamiento completado en {processing_time:.2f} segundos. "
                       f"Confianza: {confidence_score:.2f}")
            
            return CelsiaOCRResponse(
                success=True,
                invoice_data=invoice_data,
                raw_ocr=ocr_result,
                confidence_score=confidence_score,
                processing_time=processing_time,
                message="Factura procesada exitosamente"
            )
            
        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            error_msg = f"Error procesando factura de Celsia: {str(e)}"
            logger.error(error_msg)
            
            return CelsiaOCRResponse(
                success=False,
                invoice_data=None,
                raw_ocr=OCRResponse(
                    success=False,
                    text_detections=[],
                    full_text="",
                    processing_time=processing_time,
                    message=error_msg
                ),
                confidence_score=0.0,
                processing_time=processing_time,
                message=error_msg
            )
    
    def _extract_celsia_data(self, full_text: str, text_detections: List) -> CelsiaInvoiceData:
        """
        Extraer datos específicos de Celsia del texto OCR
        
        Args:
            full_text: Texto completo extraído
            text_detections: Lista de detecciones individuales
            
        Returns:
            CelsiaInvoiceData: Datos estructurados de la factura
        """
        invoice_data = CelsiaInvoiceData()
        
        # Texto normalizado para búsquedas
        normalized_text = self._normalize_text(full_text)
        
        # Extraer número de factura
        invoice_data.numero_factura = self._extract_invoice_number(normalized_text)
        
        # Extraer fechas
        dates = self._extract_dates(normalized_text)
        invoice_data.fecha_emision = dates.get('emision')
        invoice_data.fecha_vencimiento = dates.get('vencimiento')
        invoice_data.periodo_facturado = dates.get('periodo')
        
        # Extraer información del cliente
        cliente_info = self._extract_customer_info(normalized_text)
        invoice_data.nombre_cliente = cliente_info.get('nombre')
        invoice_data.direccion = cliente_info.get('direccion')
        invoice_data.codigo_cliente = cliente_info.get('codigo')
        invoice_data.numero_cuenta = cliente_info.get('cuenta')
        invoice_data.estrato = cliente_info.get('estrato')
        
        # Extraer consumo eléctrico
        consumo_info = self._extract_consumption_info(normalized_text)
        invoice_data.consumo_kwh = consumo_info.get('consumo')
        invoice_data.lectura_anterior = consumo_info.get('lectura_anterior')
        invoice_data.lectura_actual = consumo_info.get('lectura_actual')
        
        # Extraer montos
        montos_info = self._extract_amounts(normalized_text)
        invoice_data.valor_consumo = montos_info.get('valor_consumo')
        invoice_data.cargo_fijo = montos_info.get('cargo_fijo')
        invoice_data.subsidios_contribuciones = montos_info.get('subsidios')
        invoice_data.total_pagar = montos_info.get('total')
        
        # Extraer tipo de uso
        invoice_data.tipo_uso = self._extract_usage_type(normalized_text)
        
        return invoice_data
    
    def _normalize_text(self, text: str) -> str:
        """Normalizar texto para mejorar las búsquedas"""
        # Convertir a minúsculas y limpiar espacios extra
        normalized = re.sub(r'\s+', ' ', text.lower().strip())
        
        # Normalizar caracteres especiales
        replacements = {
            'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u', 'ñ': 'n',
            'ü': 'u'
        }
        
        for old, new in replacements.items():
            normalized = normalized.replace(old, new)
        
        return normalized
    
    def _extract_invoice_number(self, text: str) -> Optional[str]:
        """Extraer número de factura"""
        for pattern in self.factura_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        return None
    
    def _extract_dates(self, text: str) -> Dict[str, Optional[str]]:
        """Extraer fechas relevantes"""
        dates = {
            'emision': None,
            'vencimiento': None,
            'periodo': None
        }
        
        # Buscar fecha de emisión
        emision_pattern = r'(?i)(?:fecha\s+de\s+)?(?:emisión|emision|expedición|expedicion)\s*:?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})'
        match = re.search(emision_pattern, text)
        if match:
            dates['emision'] = match.group(1)
        
        # Buscar fecha de vencimiento
        vencimiento_pattern = r'(?i)(?:fecha\s+de\s+)?vencimiento\s*:?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})'
        match = re.search(vencimiento_pattern, text)
        if match:
            dates['vencimiento'] = match.group(1)
        
        # Buscar periodo facturado
        periodo_pattern = r'(?i)periodo\s+facturado\s*:?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})\s*(?:al|a)\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})'
        match = re.search(periodo_pattern, text)
        if match:
            dates['periodo'] = f"{match.group(1)} al {match.group(2)}"
        
        return dates
    
    def _extract_customer_info(self, text: str) -> Dict[str, Optional[str]]:
        """Extraer información del cliente"""
        info = {
            'nombre': None,
            'direccion': None,
            'codigo': None,
            'cuenta': None,
            'estrato': None
        }
        
        # Nombre del cliente
        nombre_pattern = r'(?i)(?:nombre|cliente)\s*:?\s*([A-ZÁÉÍÓÚÑa-záéíóúñ][a-záéíóúñ\s]+?)(?:\s*\n|\s*(?:direccion|dirección|codigo|código))'
        match = re.search(nombre_pattern, text)
        if match:
            info['nombre'] = match.group(1).strip().title()
        
        # Dirección
        direccion_pattern = r'(?i)direcci[óo]n\s*:?\s*([A-Za-z0-9\s\#\-\,\.]+?)(?:\s*\n|\s*(?:codigo|código|estrato|telefono|teléfono))'
        match = re.search(direccion_pattern, text)
        if match:
            info['direccion'] = match.group(1).strip()
        
        # Código de cliente
        codigo_pattern = r'(?i)c[óo]digo\s+cliente\s*:?\s*(\d+)'
        match = re.search(codigo_pattern, text)
        if match:
            info['codigo'] = match.group(1)
        
        # Número de cuenta
        cuenta_pattern = r'(?i)n[úu]mero\s+de\s+cuenta\s*:?\s*([A-Z0-9\-]+)'
        match = re.search(cuenta_pattern, text)
        if match:
            info['cuenta'] = match.group(1)
        
        # Estrato
        estrato_pattern = r'(?i)estrato\s*:?\s*(\d)'
        match = re.search(estrato_pattern, text)
        if match:
            info['estrato'] = match.group(1)
        
        return info
    
    def _extract_consumption_info(self, text: str) -> Dict[str, Optional[float]]:
        """Extraer información de consumo eléctrico"""
        info = {
            'consumo': None,
            'lectura_anterior': None,
            'lectura_actual': None
        }
        
        # Consumo en kWh
        consumo_pattern = r'(?i)(?:consumo|energia\s+consumida)\s*:?\s*(\d+(?:\.\d+)?)\s*kwh'
        match = re.search(consumo_pattern, text)
        if match:
            info['consumo'] = float(match.group(1))
        
        # Lectura anterior
        anterior_pattern = r'(?i)lectura\s+anterior\s*:?\s*(\d+(?:\.\d+)?)'
        match = re.search(anterior_pattern, text)
        if match:
            info['lectura_anterior'] = float(match.group(1))
        
        # Lectura actual
        actual_pattern = r'(?i)lectura\s+actual\s*:?\s*(\d+(?:\.\d+)?)'
        match = re.search(actual_pattern, text)
        if match:
            info['lectura_actual'] = float(match.group(1))
        
        return info
    
    def _extract_amounts(self, text: str) -> Dict[str, Optional[float]]:
        """Extraer montos monetarios"""
        amounts = {
            'total': None,
            'valor_consumo': None,
            'cargo_fijo': None,
            'subsidios': None
        }
        
        # Total a pagar
        total_pattern = r'(?i)total\s+a\s+pagar\s*:?\s*\$?\s*([\d,\.]+)'
        match = re.search(total_pattern, text)
        if match:
            amounts['total'] = self._parse_amount(match.group(1))
        
        # Valor del consumo
        consumo_pattern = r'(?i)valor\s+del?\s+consumo\s*:?\s*\$?\s*([\d,\.]+)'
        match = re.search(consumo_pattern, text)
        if match:
            amounts['valor_consumo'] = self._parse_amount(match.group(1))
        
        # Cargo fijo
        fijo_pattern = r'(?i)cargo\s+fijo\s*:?\s*\$?\s*([\d,\.]+)'
        match = re.search(fijo_pattern, text)
        if match:
            amounts['cargo_fijo'] = self._parse_amount(match.group(1))
        
        # Subsidios o contribuciones
        subsidio_pattern = r'(?i)(?:subsidio[s]?|contribuci[óo]n[es]?)\s*:?\s*\$?\s*([\d,\.]+)'
        match = re.search(subsidio_pattern, text)
        if match:
            amounts['subsidios'] = self._parse_amount(match.group(1))
        
        return amounts
    
    def _extract_usage_type(self, text: str) -> Optional[str]:
        """Extraer tipo de uso"""
        for pattern in self.uso_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).lower()
        return None
    
    def _parse_amount(self, amount_str: str) -> Optional[float]:
        """Convertir string de monto a float"""
        try:
            # Limpiar string (remover comas, espacios)
            cleaned = re.sub(r'[,\s]', '', amount_str)
            return float(cleaned)
        except ValueError:
            return None
    
    def _calculate_confidence_score(self, invoice_data: CelsiaInvoiceData, ocr_result: OCRResponse) -> float:
        """
        Calcular puntuación de confianza basada en los datos extraídos
        
        Args:
            invoice_data: Datos estructurados extraídos
            ocr_result: Resultado del OCR básico
            
        Returns:
            float: Puntuación de confianza (0-1)
        """
        score = 0.0
        max_score = 0.0
        
        # Factores de peso para diferentes campos
        weights = {
            'numero_factura': 0.15,
            'fecha_emision': 0.1,
            'fecha_vencimiento': 0.1,
            'nombre_cliente': 0.15,
            'consumo_kwh': 0.15,
            'total_pagar': 0.2,
            'direccion': 0.1,
            'tipo_uso': 0.05
        }
        
        # Evaluar cada campo
        for field, weight in weights.items():
            max_score += weight
            value = getattr(invoice_data, field)
            if value is not None:
                score += weight
        
        # Bonus por confianza promedio del OCR
        avg_confidence = sum(det.confidence for det in ocr_result.text_detections) / len(ocr_result.text_detections) if ocr_result.text_detections else 0
        ocr_bonus = avg_confidence * 0.2
        
        total_score = min(1.0, (score / max_score) + ocr_bonus)
        
        return round(total_score, 3)
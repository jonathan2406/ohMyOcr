"""
Servicio principal de OCR usando EasyOCR
"""
import easyocr
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import time
import logging
from typing import List, Tuple, Optional, Union
import io
import base64

from ..models import OCRResponse, TextDetection, BoundingBox
from config import config

logger = logging.getLogger(__name__)


class OCRService:
    """Servicio principal para procesamiento OCR con EasyOCR"""
    
    def __init__(self):
        """Inicializar el servicio OCR"""
        self.reader = None
        self._initialize_reader()
    
    def _initialize_reader(self):
        """Inicializar el lector de EasyOCR"""
        try:
            logger.info("Inicializando EasyOCR...")
            self.reader = easyocr.Reader(
                config.OCR_LANGUAGES,
                gpu=config.OCR_GPU,
                verbose=config.OCR_VERBOSE
            )
            logger.info("EasyOCR inicializado correctamente")
        except Exception as e:
            logger.error(f"Error al inicializar EasyOCR: {str(e)}")
            raise
    
    def is_ready(self) -> bool:
        """Verificar si el servicio OCR está listo"""
        return self.reader is not None
    
    def preprocess_image(self, image: Union[np.ndarray, Image.Image]) -> np.ndarray:
        """
        Preprocesar imagen para mejorar la precisión del OCR
        
        Args:
            image: Imagen de entrada (numpy array o PIL Image)
            
        Returns:
            np.ndarray: Imagen preprocesada
        """
        try:
            # Convertir PIL Image a numpy array si es necesario
            if isinstance(image, Image.Image):
                image = np.array(image)
            
            # Convertir a escala de grises si es necesario
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            else:
                gray = image.copy()
            
            # Aplicar filtro gaussiano para reducir ruido
            blurred = cv2.GaussianBlur(gray, (3, 3), 0)
            
            # Mejorar contraste usando CLAHE
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(blurred)
            
            # Aplicar umbralización adaptativa
            thresh = cv2.adaptiveThreshold(
                enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY, 11, 2
            )
            
            # Operaciones morfológicas para limpiar la imagen
            kernel = np.ones((2, 2), np.uint8)
            cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            
            return cleaned
            
        except Exception as e:
            logger.error(f"Error en preprocesamiento: {str(e)}")
            # Retornar imagen original si falla el preprocesamiento
            if isinstance(image, Image.Image):
                return np.array(image)
            return image
    
    def extract_text_from_image(self, 
                               image: Union[np.ndarray, str, bytes], 
                               preprocess: bool = True) -> OCRResponse:
        """
        Extraer texto de una imagen usando EasyOCR
        
        Args:
            image: Imagen (numpy array, ruta de archivo, o bytes)
            preprocess: Si aplicar preprocesamiento a la imagen
            
        Returns:
            OCRResponse: Resultado del procesamiento OCR
        """
        start_time = time.time()
        
        try:
            # Verificar que el lector esté inicializado
            if not self.is_ready():
                raise Exception("EasyOCR no está inicializado")
            
            # Procesar la imagen según su tipo
            processed_image = self._prepare_image(image, preprocess)
            
            # Ejecutar OCR
            logger.info("Ejecutando OCR...")
            results = self.reader.readtext(processed_image)
            
            # Procesar resultados
            text_detections = []
            full_text_parts = []
            
            for detection in results:
                bbox_coords, text, confidence = detection
                
                # Convertir coordenadas del bounding box
                bbox = self._convert_bbox(bbox_coords)
                
                # Crear objeto TextDetection
                text_detection = TextDetection(
                    text=text.strip(),
                    confidence=float(confidence),
                    bbox=bbox
                )
                
                text_detections.append(text_detection)
                
                # Agregar al texto completo si la confianza es suficiente
                if confidence > 0.3:  # Umbral mínimo de confianza
                    full_text_parts.append(text.strip())
            
            # Combinar texto completo
            full_text = " ".join(full_text_parts)
            
            processing_time = time.time() - start_time
            
            logger.info(f"OCR completado en {processing_time:.2f} segundos. "
                       f"Detectados {len(text_detections)} elementos de texto.")
            
            return OCRResponse(
                success=True,
                text_detections=text_detections,
                full_text=full_text,
                processing_time=processing_time,
                message=f"Procesamiento exitoso. {len(text_detections)} elementos detectados."
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"Error en OCR: {str(e)}"
            logger.error(error_msg)
            
            return OCRResponse(
                success=False,
                text_detections=[],
                full_text="",
                processing_time=processing_time,
                message=error_msg
            )
    
    def _prepare_image(self, image: Union[np.ndarray, str, bytes], preprocess: bool) -> np.ndarray:
        """
        Preparar imagen para procesamiento OCR
        
        Args:
            image: Imagen en varios formatos
            preprocess: Si aplicar preprocesamiento
            
        Returns:
            np.ndarray: Imagen preparada
        """
        # Si es una ruta de archivo
        if isinstance(image, str):
            img = cv2.imread(image)
            if img is None:
                raise ValueError(f"No se pudo cargar la imagen desde: {image}")
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Si es bytes (por ejemplo, de una subida de archivo)
        elif isinstance(image, bytes):
            img_array = np.frombuffer(image, np.uint8)
            img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
            if img is None:
                raise ValueError("No se pudo decodificar la imagen desde bytes")
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Si ya es numpy array
        elif isinstance(image, np.ndarray):
            img = image.copy()
        
        else:
            raise ValueError(f"Formato de imagen no soportado: {type(image)}")
        
        # Aplicar preprocesamiento si se solicita
        if preprocess:
            img = self.preprocess_image(img)
        
        return img
    
    def _convert_bbox(self, bbox_coords: List[List[float]]) -> BoundingBox:
        """
        Convertir coordenadas de bounding box de EasyOCR a formato estándar
        
        Args:
            bbox_coords: Coordenadas del bounding box de EasyOCR
            
        Returns:
            BoundingBox: Objeto BoundingBox normalizado
        """
        # EasyOCR devuelve coordenadas como [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
        # Convertir a formato x1, y1, x2, y2 (superior izquierda, inferior derecha)
        
        x_coords = [point[0] for point in bbox_coords]
        y_coords = [point[1] for point in bbox_coords]
        
        x1 = min(x_coords)
        y1 = min(y_coords)
        x2 = max(x_coords)
        y2 = max(y_coords)
        
        return BoundingBox(x1=x1, y1=y1, x2=x2, y2=y2)
    
    def extract_text_by_regions(self, 
                               image: Union[np.ndarray, str, bytes],
                               regions: List[Tuple[int, int, int, int]]) -> List[OCRResponse]:
        """
        Extraer texto de regiones específicas de una imagen
        
        Args:
            image: Imagen completa
            regions: Lista de regiones (x1, y1, x2, y2) para extraer texto
            
        Returns:
            List[OCRResponse]: Lista de resultados OCR para cada región
        """
        results = []
        
        try:
            # Preparar imagen base
            base_image = self._prepare_image(image, preprocess=False)
            
            for i, (x1, y1, x2, y2) in enumerate(regions):
                try:
                    # Extraer región
                    region = base_image[y1:y2, x1:x2]
                    
                    # Procesar región
                    result = self.extract_text_from_image(region, preprocess=True)
                    result.message = f"Región {i+1}: {result.message}"
                    
                    results.append(result)
                    
                except Exception as e:
                    logger.error(f"Error procesando región {i+1}: {str(e)}")
                    results.append(OCRResponse(
                        success=False,
                        text_detections=[],
                        full_text="",
                        processing_time=0.0,
                        message=f"Error en región {i+1}: {str(e)}"
                    ))
            
        except Exception as e:
            logger.error(f"Error general en procesamiento por regiones: {str(e)}")
        
        return results
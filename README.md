# OCR Backend para Facturas de Celsia

Backend especializado para extraer información de facturas de Celsia usando EasyOCR y FastAPI.

## Características

- 🔍 **OCR Avanzado**: Utiliza EasyOCR para reconocimiento de texto en español
- 📄 **Parser Especializado**: Extrae datos específicos de facturas de Celsia
- 🚀 **API REST**: Endpoints fáciles de integrar
- 📊 **Procesamiento en Lote**: Soporte para múltiples archivos
- 🔧 **Preprocesamiento**: Mejora automática de imágenes
- 📈 **Métricas de Confianza**: Puntuación de calidad de extracción

## Instalación

### 1. Clonar el repositorio
```bash
git clone <repository-url>
cd ohMyOcr
```

### 2. Crear entorno virtual
```bash
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

### 3. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno
```bash
cp config.env.example .env
# Editar .env según tus necesidades
```

## Uso

### Iniciar el servidor
```bash
python main.py
```

El servidor estará disponible en `http://localhost:8000`

### Documentación de la API
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Endpoints Principales

### 1. OCR Básico
```bash
POST /api/v1/ocr/basic
```
Extrae texto de cualquier imagen.

### 2. OCR para Facturas de Celsia
```bash
POST /api/v1/ocr/celsia
```
Procesa facturas de Celsia y extrae datos estructurados.

### 3. Procesamiento en Lote
```bash
POST /api/v1/ocr/batch
POST /api/v1/ocr/celsia/batch
```

### 4. Estado del Servicio
```bash
GET /api/v1/health
```

## Ejemplo de Uso

### Procesamiento básico con curl
```bash
curl -X POST "http://localhost:8000/api/v1/ocr/basic" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@factura.jpg" \
     -F "preprocess=true"
```

### Procesamiento de factura Celsia
```bash
curl -X POST "http://localhost:8000/api/v1/ocr/celsia" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@factura_celsia.pdf"
```

## Estructura del Proyecto

```
ohMyOcr/
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py          # Rutas de la API
│   ├── services/
│   │   ├── __init__.py
│   │   ├── ocr_service.py     # Servicio principal OCR
│   │   └── celsia_parser.py   # Parser especializado Celsia
│   ├── __init__.py
│   └── models.py              # Modelos de datos
├── temp/                      # Archivos temporales
├── config.py                  # Configuración
├── config.env.example         # Ejemplo de variables de entorno
├── main.py                   # Aplicación principal
├── requirements.txt          # Dependencias
└── README.md
```

## Datos Extraídos de Facturas Celsia

El sistema extrae automáticamente:

### Información del Cliente
- Nombre del cliente
- Dirección de servicio
- Código de cliente
- Número de cuenta
- Estrato socioeconómico

### Información de la Factura
- Número de factura
- Fecha de emisión
- Fecha de vencimiento
- Período facturado

### Consumo Eléctrico
- Consumo en kWh
- Lectura anterior
- Lectura actual

### Montos
- Valor del consumo
- Cargo fijo
- Subsidios/contribuciones
- Total a pagar

### Otros
- Tipo de uso (residencial/comercial)

## Configuración

### Variables de Entorno

```bash
# Configuración de la aplicación
APP_NAME=Celsia OCR Backend
DEBUG=True
HOST=localhost
PORT=8000

# Configuración de OCR
OCR_LANGUAGES=["es", "en"]
OCR_GPU=False

# Configuración de archivos
MAX_FILE_SIZE=10485760  # 10MB
```

### Formatos Soportados
- JPG/JPEG
- PNG
- PDF
- TIFF
- BMP

## Desarrollo

### Ejecutar en modo desarrollo
```bash
python main.py
```

### Estructura de respuesta típica
```json
{
  "success": true,
  "invoice_data": {
    "numero_factura": "CEL123456789",
    "nombre_cliente": "Juan Pérez",
    "total_pagar": 156750.50,
    "consumo_kwh": 180.5,
    "fecha_vencimiento": "15/02/2025"
  },
  "confidence_score": 0.87,
  "processing_time": 2.34,
  "message": "Factura procesada exitosamente"
}
```

## Consideraciones de Rendimiento

- **GPU**: El OCR puede usar GPU si está disponible
- **Memoria**: ~500MB RAM por instancia
- **Tiempo**: ~2-5 segundos por factura típica
- **Límites**: Máximo 10MB por archivo

## Solución de Problemas

### Error común: "EasyOCR no está inicializado"
Asegúrate de tener suficiente memoria RAM y conectividad a internet para la primera descarga de modelos.

### Baja precisión en OCR
- Verificar calidad de la imagen
- Asegurar que el texto esté horizontal
- Considerar usar `preprocess=true`

## Licencia

Este proyecto está bajo licencia MIT.

## Contribuir

1. Fork el proyecto
2. Crear rama para feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit cambios (`git commit -am 'Agregar nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Crear Pull Request
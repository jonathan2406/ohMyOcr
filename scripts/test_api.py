#!/usr/bin/env python3
"""
Script de prueba para el API de OCR de facturas de Celsia
"""
import requests
import json
import os
from pathlib import Path

# Configuración
API_BASE_URL = "http://localhost:8000/api/v1"
TEST_IMAGE_PATH = "test_images/factura_celsia_ejemplo.jpg"  # Cambiar por tu imagen de prueba


def test_health():
    """Probar endpoint de salud"""
    print("🔍 Probando endpoint de salud...")
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_basic_ocr(image_path: str):
    """Probar OCR básico"""
    print(f"\n🔍 Probando OCR básico con {image_path}...")
    
    if not os.path.exists(image_path):
        print(f"❌ Archivo no encontrado: {image_path}")
        return False
    
    try:
        with open(image_path, 'rb') as f:
            files = {'file': f}
            data = {'preprocess': True}
            response = requests.post(f"{API_BASE_URL}/ocr/basic", files=files, data=data)
        
        print(f"Status: {response.status_code}")
        result = response.json()
        
        if response.status_code == 200:
            print(f"✅ Éxito! Texto extraído ({len(result['text_detections'])} detecciones)")
            print(f"Tiempo: {result['processing_time']:.2f}s")
            print(f"Texto completo (primeros 200 chars): {result['full_text'][:200]}...")
        else:
            print(f"❌ Error: {result}")
        
        return response.status_code == 200
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_celsia_ocr(image_path: str):
    """Probar OCR específico para Celsia"""
    print(f"\n🔍 Probando OCR de Celsia con {image_path}...")
    
    if not os.path.exists(image_path):
        print(f"❌ Archivo no encontrado: {image_path}")
        return False
    
    try:
        with open(image_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(f"{API_BASE_URL}/ocr/celsia", files=files)
        
        print(f"Status: {response.status_code}")
        result = response.json()
        
        if response.status_code == 200:
            print(f"✅ Éxito! Factura procesada")
            print(f"Confianza: {result['confidence_score']:.3f}")
            print(f"Tiempo: {result['processing_time']:.2f}s")
            
            # Mostrar datos extraídos
            invoice_data = result.get('invoice_data', {})
            if invoice_data:
                print("\n📄 Datos extraídos:")
                for key, value in invoice_data.items():
                    if value is not None:
                        print(f"  {key}: {value}")
            else:
                print("No se extrajeron datos estructurados")
        else:
            print(f"❌ Error: {result}")
        
        return response.status_code == 200
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def create_test_image():
    """Crear imagen de prueba si no existe"""
    test_dir = Path("test_images")
    test_dir.mkdir(exist_ok=True)
    
    # Si no hay imagen de prueba, crear una imagen simple con texto
    if not os.path.exists(TEST_IMAGE_PATH):
        try:
            from PIL import Image, ImageDraw, ImageFont
            
            # Crear imagen simple con texto de ejemplo
            img = Image.new('RGB', (800, 600), color='white')
            draw = ImageDraw.Draw(img)
            
            # Texto de ejemplo (simular factura)
            sample_text = [
                "CELSIA S.A. E.S.P.",
                "Factura No: CEL123456789",
                "Cliente: Juan Pérez García",
                "Dirección: Calle 123 #45-67",
                "Consumo: 180 kWh",
                "Total a pagar: $156,750"
            ]
            
            y_position = 50
            for line in sample_text:
                draw.text((50, y_position), line, fill='black')
                y_position += 40
            
            img.save(TEST_IMAGE_PATH)
            print(f"📝 Imagen de prueba creada: {TEST_IMAGE_PATH}")
            
        except ImportError:
            print("⚠️  Pillow no disponible. Por favor proporciona una imagen de prueba en test_images/")
            return False
    
    return True


def main():
    """Función principal de pruebas"""
    print("🚀 Iniciando pruebas del API de OCR Celsia")
    print("=" * 50)
    
    # Verificar que el servidor esté corriendo
    if not test_health():
        print("\n❌ El servidor no está disponible. Asegúrate de que esté corriendo.")
        print("Para iniciar el servidor: python main.py")
        return
    
    # Crear imagen de prueba si es necesario
    if not create_test_image():
        print("\n⚠️  No hay imagen de prueba disponible.")
        print(f"Por favor coloca una imagen de factura en: {TEST_IMAGE_PATH}")
        return
    
    # Ejecutar pruebas
    print("\n" + "=" * 50)
    success_count = 0
    total_tests = 2
    
    if test_basic_ocr(TEST_IMAGE_PATH):
        success_count += 1
    
    if test_celsia_ocr(TEST_IMAGE_PATH):
        success_count += 1
    
    # Resumen
    print("\n" + "=" * 50)
    print(f"📊 Resumen de pruebas: {success_count}/{total_tests} exitosas")
    
    if success_count == total_tests:
        print("🎉 ¡Todas las pruebas pasaron!")
    else:
        print("⚠️  Algunas pruebas fallaron. Revisa los logs del servidor.")


if __name__ == "__main__":
    main()
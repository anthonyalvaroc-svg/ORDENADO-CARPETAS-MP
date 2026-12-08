# Ordenador Automático de Fotos de Inspección (Telecomunicaciones)

Aplicación web híbrida desarrollada en Python y Streamlit que clasifica automáticamente lotes masivos (1,000 a 2,000+ archivos) de fotografías, videos y formatos PDF de mantenimiento preventivo e inspecciones F17 utilizando la API de Google Gemini.

## Características
- **API Key por usuario:** Cada usuario ingresa su propia clave de Google AI Studio directamente en la pantalla principal y puede validarla antes de iniciar.
- **Modo Subir Archivos / ZIP (Hasta 10 GB):** Permite subir paquetes comprimidos `.ZIP` o archivos sueltos desde el navegador y descargar toda la estructura ordenada en un nuevo `.ZIP`.
- **Modo Carpeta Local (PC):** Ordena directorios locales directamente en el disco duro sin límite de tamaño.
- **Procesamiento en paralelo:** Clasificación multihilo (1 a 8 fotos simultáneas) para agilizar lotes grandes.

## Instalación y Uso Local

1. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

2. Ejecuta la aplicación web:
   ```bash
   streamlit run app.py
   ```

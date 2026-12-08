# -*- coding: utf-8 -*-
import os
import shutil
import base64
import time
import unicodedata
import requests
import io
import json
import zipfile
import tempfile
import subprocess
import sys
from itertools import cycle
from concurrent.futures import ThreadPoolExecutor, as_completed
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    SOPORTE_HEIC = True
except ImportError:
    SOPORTE_HEIC = False

st.set_page_config(page_title="Ordenador Telecom IA", page_icon="📡", layout="wide")

if "detener_proceso" not in st.session_state:
    st.session_state.detener_proceso = False
if "ruta_seleccionada_pc" not in st.session_state:
    st.session_state.ruta_seleccionada_pc = ""

MODELOS_PERMITIDOS = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-3.5-flash",
    "gemini-3.8-flash"
]

CARPETAS_DESTINO = [
    "1. F17-CARPETA DE FOTOS",
    "2. FORMATOS MP",
    "3. MANTENIMIENTO PREVENTIVO",
    "0. PARA REVISAR"
]

ESTRUCTURA = {
    "3. MANTENIMIENTO PREVENTIVO": [
        "1. Personal con EPPs & Equipos utilizados | FOTO DE PERSONAL CON EPPS Y CHARLA DE 5 MINUTOS, EQUIPOS UTILIZADOS, TELUROMETRO, PINZA, DESARMADORES, BRUJULA, ETC. NO hojas escaneadas ni PDF.",
        "2. Altura de torre | FOTO DE ARRIBA HACIA ABAJO, DE ABAJO HACIA ARRIBA. INCLUYE ALTURA TORRE BASE, ROLDANA SUPERIOR E INFERIOR",
        "3. Medida de pedestal | FOTO PANORAMICA DE ALTURA, LARGO Y ANCHO DE PEDESTAL",
        "4. Limpieza de fanales | FOTOS LIMPIEZA DE FANALES Y FOTOCELDA",
        "5. Limpieza de pozos | FOTOS LIMPIEZA DE POZOS TIERRA, INCLUYE PINTADO",
        "6. Limpieza del site y Polimero | FOTOS DE LIMPIEZA DE PISOS, PAREDES, ESCALERILLA, BASTIDORES, POLIMERO O PVC EN TORRE",
        "7. Trabajo en contador | FOTOS PANORAMICA, LIMPIEZA Y MEDICION DE CONTADORES",
        "8. Aceitado en chapas y bisagras | FOTOS DE LIMPIEZA Y ACEITADO DE CHAPAS, BISAGRAS DE TODAS LAS PUERTAS EN SITE",
        "9. Validacion de diagrama unifilar de tableros | FOTOS DIBUJAR EN HOJA EL DIAGRAMA ACTUAL DESDE SUMINISTRO HACIA TABLEROS INCLUYE TODAS LAS LLAVES",
        "10. Prueba de espesor | FOTOS DE ESPESOR DE PINTURA Y GALVANIZADO EN VALOR mils EN VARIAS PARTES DE LA TORRE",
        "11. Prueba de adherencia | FOTOS DE CORTE, CINTA CERRADA, CINTA ABIERTA EN VARIAS PARTES DE LA TORRE",
        "12. Limpieza y engrase de BT | FOTOS ANTES, CON ESPATULA Y DESPUES ENGRASADO DE TODAS LAS BARRAS EN PISO Y TORRE",
        "13. Mantenimiento de tableros | FOTOS DE LIMPIEZA CON BROCHA Y TORQUE DE TODOS LOS TABLEROS EN LA ESTACION",
        "14. Medicion de tableros | FOTOS DE MEDICIONES DE AMPERIOS (R,S,T) Y VOLTAJE (RS, RT, ST) EN I.G Y SALIDA DE EQUIPOS O TABLERO OPERADOR",
        "15. Limpieza de pedestal | FOTOS DE LIMPIEZA CON ESCOBA EN PEDESTAL Y BASE DE VIENTOS U ARRIOSTRES",
        "16. Mantenimiento y medidas de equipos en piso | FOTOS DE MANTENIMIENTO DE LIMPIEZA CON ESCOBA Y MEDICION CON WINCHA DE TODOS LOS EQUIPOS EN PISO (ANCHO, LARGO Y ALTURA)",
        "17. Brujula | FOTOS DE BRUJULA Y ESCRITO CON PLUMON EL AZIMUT EN LA PATA DE TORRE",
        "18. GPS | FOTOS PANORAMICA Y DE CERCA A GPS EN BASE DE TORRE, QUE SE NOTE LAS COORDENADAS (GRADOS, MINUTOS Y SEGUNDOS)",
        "19. Altura de edificio | ALTURA EDIFICIO, ALTURA PARAPETO, ALTURA ESCALERA AZOTEA",
        "20. Uso de nivel | FOTO PANORAMICA DE NIVEL EN MONTANTE DE TORRE, EN TORRE VENTADA, MASTIL Y AUTOSOPORTADA, MONOPOLO",
        "21. Aplicacion de spray | FOTO APLICACION EN ACCESORIOS DE LINEA DE VIDA, ACCESORIOS DE VIENTOS, GRAMPAS Y GRILLETES SI ESTAN OXIDADOS",
        "22. Soportes vacios en torre, mastil, altura y azimut | FOTOS PANORAMICA DE TUBO, FOTO DE MEDIDA DE TUBO, AZIMUT, ALTURA EJE DE TUBO DE TODOS LOS SOPORTES VACIOS",
        "23. Vistas de las cordenadas de cada arista del site | FOTOS PANORAMICA DE GPS EN CADA ESQUINA DE SALA EQUIPOS, ESCRIBIR CON PLUMON A, B, C, D",
        "24. Vistas de las medidas del perimetro del site | FOTOS PANORAMICA Y CERCA DE MEDIDA DE WINCHA DE ANCHO, LARGO Y ALTURA DE SALA DE EQUIPO",
        "25. Mantenimiento de ramas y hojas del monopolo | FOTOS DE LIMPIEZA DE OJOS Y CAMBIO DE CINTILLO DE HOJAS EN MIMETIZADO SI APLICA",
        "26. Mantenimiento de aires forzados y video de funcionamiento | FOTOS DE PANORAMICA, LIMPIEZA, PLACAS, MEDICION DE INYECTOR Y EXTRACTOR, FOTOS EXTERIOR DE EXTRACTOR Y LIMPIEZA REJILLA",
        "27. Altura soporte ocupados | FOTOS PANORAMICA DE ALTURA DE EJE DE SOPORTES OCUPADOS. ESCRIBIR QUE OPERADOR Y EQUIPO ESTA EN ESE SOPORTE",
        "28. Vista de Azotea | FOTOS PANORAMICA DE AZOTEA DE PROPIETARIO POR LOS 4 LADOS",
        "29. Vista de Limpieza exterior 4 lados | FOTOS DE LIMPIEZA EXTERIOR, LIMPIAR BASURA Y MALEZA 1 METRO Y MEDIO APROX. FOTOS DE ANTES Y DESPUES",
        "30. Fotos del mtto de video camara | FOTOS DE LIMPIEZA DE CAMARA, TORQUE TABLERO. REINICIAR CAMARA SI REQUIERE, VERIFICAR FUNCIONAMIENTO"
    ],
    "1. F17-CARPETA DE FOTOS": [
        "1. Caminos | FOTOS CAMINOS, CALLES DESDE CUSTODIO HACIA SITE, INCLUYE CAMINATA HACIA CERRO",
        "2. Edificio & Cercos | FOTOS PANORAMICAS DEL EDIFICIO O SITE POR LOS 4 LADOS",
        "3. Medidor & Tableros & Contadores | FOTOS PANORAMICAS DE LOS TABLEROS, SUMINISTROS Y CONTADORES",
        "4. Accesos & Puertas | FOTOS DE ACCESO A EDIFICIO, PUERTAS, ESCALERAS INCLUYE LLAVES O CANDADOS",
        "5. Base de torre & Linea de Vida | FOTOS DE PEDESTAL DE TORRE Y BASE DE VIENTOS O ARRIOSTRES POR LOS 4 LADOS",
        "6. Equipos en piso & Losas | FOTOS PANORAMICOS DE GABINETES INCLUYE PLATAFORMA, MODULOS, GPS EN PISO",
        "7. Sistema de puesta a tierra | FOTOS DE BARRAS EN PISO Y TORRE. CABLE DE BAJADA DE ATERRAMIENTO. PARARRAYO Y CABLE DE BAJADA. POZOS TIERRA LIMPIEZA Y MEDICIONES",
        "8. Portacables & Escalerillas rack | FOTOS DE ESCALERILLA EN PISO Y TORRE",
        "9. Sistema de balizamiento | FOTOS DE FANALES, FOTOCELDA, CABLE VULCANIZADO, LIMPIEZA DE FANALES Y PRUEBA DE FUNCIONAMIENTO",
        "10. Equipos en torre | FOTOS PANORAMICO DE EQUIPOS, ETIQUETA, CABLES, INICIO Y FIN DE SOPORTES, MEDICION DE TUBO, ALTURA DE EQUIPO",
        "11. Vista encima de torre | FOTOS DE TORRES HACIA ABAJO POR LOS 4 LADOS",
        "12. Vista panoramica de torre | FOTOS PANORAMICO DE TORRE INCLUYE ZOOM DE AREA DE ROLDANA POR LOS 4 LADOS",
        "13. Vista de site general | FOTOS GENERALES, PISOS, PAREDES, EQUIPOS, LETRERO, LUMINARIAS, TOMACORRIENTES, TECHOS, SOPORTES",
        "14. Transformadores & Postes | FOTOS DE POSTES DE COMETIDA, FOTOS DE POSTE DE TRANSFORMADOR INCLUYE ZOOM A TRANSFORMADOR",
        "15. Vistas de 30 encima de torre cada foto SMB | FOTOS EN HORIZONTAL 12 FOTOS CADA 30 GRADOS, FOTOS BARRIDO 0 A 180 Y 180 A 360 (3 RONDAS)",
        "16. Generadores | FOTOS DE GENERADORES, TANQUE COMBUSTIBLE, FOTOS DE AREA DE GENERADOR",
        "17. Estado de torre | FOTOS DE ANGULOS, PERNERIA Y PRUEBA DE TORQUE, ESTADO DE PINTURA. VERIFICAR CORROSION Y FALTANTES",
        "18. Vista panoramica de la estacion por dentro y fuera | FOTOS PANORAMICAS DE PAREDES POR DENTRO Y FUERA POR 4 LADOS",
        "19. Vista de ingreso de Fibra Optica, identificar Operador, abrir cajas de pase | FOTOS ETIQUETAR OPERADOR FIBRA OPTICA, FOTOS DE RECORRIDO, CAMARAS",
        "20. Diagrama Unifilar desde Medidor hasta tableros | DIBUJAR DIAGRAMA DE RECORRIDO DE SUMINISTRO ATP HACIA TABLERO ATP",
        "21. Diagrama Unifilar de Tableros | DIBUJAR DIAGRAMA DE RECORRIDO DE SUMINISTRO OPERADOR HACIA TABLERO OPERADOR",
        "22. Diagrama de traslado desde Provincia al site | ESCRIBIR EL RECORRIDO DE LA RUTA DESDE EL CUSTODIO HACIA EL SITE, ZONAS PUNTUALES Y TIEMPO",
        "23. Vista de concertina | FOTOS VERIFICAR CORROSION Y CORTADO DE CONCERTINA, INCLUYE REPARAR CONCERTINA. FOTO ANTES Y DESPUES",
        "24. Vista de buzones abiertos y cerrados | FOTOS DE BUZONES ABIERTO Y CERRADO, FIBRA OPTICA, LLAVE Y CANDADO, LIMPIEZA DE BUZONES",
        "25. Etiquetado de llaves y video de validacion | FOTOS DE LLAVES SUELTAS DEL MANOJO Y ETIQUETADO EN PISO. VIDEO FUNCIONAMIENTO DE LA LLAVE EN LA PUERTA PRINCIPAL DEL SITE",
        "26. Estado de polimero, pvc, persiana, radomo, etc | FOTOS PANORAMICA DE POLIMERO O PVC, PERNERIA, EMPALMES, PINTURA",
        "27. Vista de luminarias en poste, site, arqueta | FOTOS DE LUMINARIAS APAGADAS Y PRENDIDAS EN SALA EQUIPOS Y POSTE SI APLICA",
        "28. Fotos de gestion ambiental | FOTOS DE CHARLA Y PERSONAL CON EPPS. SENALIZACION, Y GESTION DE RESIDUOS, USO DE EPPS DE TECNICO",
        "29. Fotos de cambio de bateria | FOTOS Y VIDEOS DE PROCESO DE CAMBIO DE BATERIA, MEDICION DE BATERIA. VIDEO FUNCIONAMIENTO DE CANDADO NUEVO"
    ]
}

EXTENSIONES_IMAGEN = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic")
EXTENSIONES_DIRECTO_MP = (
    ".mp4", ".mov", ".avi", ".mkv", ".wmv", ".3gp",
    ".pdf",
    ".xlsx", ".xls", ".xlsm", ".csv",
    ".docx", ".doc"
)


def es_entorno_nube():
    if os.environ.get("STREAMLIT_SHARING_MODE") or os.environ.get("STREAMLIT_RUNTIME_ENV") == "cloud":
        return True
    if os.path.exists("/mount/src"):
        return True
    return False


def seleccionar_carpeta_windows():
    try:
        codigo_tk = (
            "import tkinter as tk; from tkinter import filedialog; "
            "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True); "
            "print(filedialog.askdirectory(title='Selecciona la carpeta con fotos de inspeccion'))"
        )
        res = subprocess.check_output([sys.executable, "-c", codigo_tk], text=True, timeout=60)
        return res.strip()
    except Exception:
        return ""


def parsear_api_keys(texto_keys):
    if not texto_keys:
        return []
    claves = []
    for linea in texto_keys.replace(",", "\n").splitlines():
        k = linea.strip()
        if k and k not in claves:
            claves.append(k)
    return claves


def normalizar_texto(texto):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return " ".join(texto.lower().strip().split())


def crear_estructura_carpetas(carpeta_base):
    mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples = {}, {}, {}
    todas_subcarpetas = []

    for c in ["0. PARA REVISAR", "2. FORMATOS MP"]:
        os.makedirs(os.path.join(carpeta_base, c), exist_ok=True)

    mapa_rutas["2. FORMATOS MP"] = os.path.join(carpeta_base, "2. FORMATOS MP")
    mapa_normalizado[normalizar_texto("2. FORMATOS MP")] = mapa_rutas["2. FORMATOS MP"]

    for carpeta_padre, subcarpetas in ESTRUCTURA.items():
        ruta_padre = os.path.join(carpeta_base, carpeta_padre)
        os.makedirs(ruta_padre, exist_ok=True)
        for item in subcarpetas:
            nombre_sub = item.split(" | ")[0].strip()
            ruta_sub = os.path.join(ruta_padre, nombre_sub)
            os.makedirs(ruta_sub, exist_ok=True)

            clave = f"{carpeta_padre}/{nombre_sub}"
            mapa_rutas[clave] = ruta_sub
            mapa_normalizado[normalizar_texto(clave)] = ruta_sub
            mapa_subcarpetas_simples[normalizar_texto(nombre_sub)] = ruta_sub
            todas_subcarpetas.append(ruta_sub)

    return mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, todas_subcarpetas


def buscar_carpeta_destino(respuesta_ia, mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, carpeta_revisar):
    if not respuesta_ia or respuesta_ia == "REVISAR":
        return carpeta_revisar

    limpia = respuesta_ia.replace("**", "").replace("`", "").strip().strip('"').strip("'")
    if limpia in mapa_rutas:
        return mapa_rutas[limpia]

    norm = normalizar_texto(limpia)
    if "formatos mp" in norm or norm == "2. formatos mp":
        return mapa_rutas["2. FORMATOS MP"]
    if norm in mapa_normalizado:
        return mapa_normalizado[norm]
    if "/" in norm:
        solo_sub = norm.split("/")[-1].strip()
        if solo_sub in mapa_subcarpetas_simples:
            return mapa_subcarpetas_simples[solo_sub]
    if norm in mapa_subcarpetas_simples:
        return mapa_subcarpetas_simples[norm]
    for clave_norm, ruta in mapa_normalizado.items():
        if clave_norm in norm:
            return ruta

    return carpeta_revisar


def construir_prompt():
    opciones = [
        "2. FORMATOS MP -> Foto escaneada o foto de hoja impresa/escrita de formatos de seguridad o gestion firmados: PETAR, ATS, SCTR, Check List de EPPs/herramientas, registro de asistencia de charla de 5 minutos o formatos administrativos. NO diagramas unifilares ni fotos de personas en campo."
    ]
    for padre, subs in ESTRUCTURA.items():
        for s in subs:
            nombre_ruta, criterio = [x.strip() for x in s.split(" | ", 1)]
            opciones.append(f"{padre}/{nombre_ruta} -> {criterio}")
    lista_texto = "\n".join(opciones)
    return (
        "Eres un ingeniero inspector experto en telecomunicaciones. Analiza esta fotografia y clasificala en UNA sola ruta exacta de la lista.\n\n"
        "REGLAS DE DESEMPATE OBLIGATORIAS:\n"
        "1. INTERVENCION VS INSPECCION: Si ves manos, personal tecnico o herramientas en uso (escoba, brocha, spray, espatula, pinza amperimetrica, telurometro, nivel, brujula, wincha, medidor de espesor mils, cinta de adherencia) o texto escrito con plumon (azimut, A/B/C/D, operador) -> clasifica en 3. MANTENIMIENTO PREVENTIVO.\n"
        "2. Si es una vista general, panoramica, estado de infraestructura o etiqueta sin herramienta realizando trabajo -> clasifica en 1. F17-CARPETA DE FOTOS.\n"
        "3. FORMATOS VS DIAGRAMAS: Hojas impresas firmadas (PETAR, ATS, SCTR, checklist, charla) -> 2. FORMATOS MP. Dibujos a mano alzada de tableros o rutas -> van a su subcarpeta de Diagrama en F17 o MP.\n\n"
        "LISTA DE RUTAS VALIDAS:\n"
        f"{lista_texto}\n\n"
        "Responde UNICAMENTE en formato JSON valido con dos claves: "
        '{"analisis": "breve descripcion de lo que ves en 10 palabras", "ruta": "RUTA_EXACTA_DE_LA_LISTA_O_REVISAR"}'
    )


def preparar_imagen_base64(ruta_imagen):
    if ruta_imagen.lower().endswith(".heic") and not SOPORTE_HEIC:
        raise RuntimeError("Falta pillow-heif")
    with Image.open(ruta_imagen) as img:
        img = img.convert("RGB")
        img.thumbnail((640, 640))
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=80)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")


def verificar_clave_individual(api_key):
    url_models = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key.strip()}"
    try:
        resp = requests.get(url_models, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            modelos_disp = [m.get("name", "").replace("models/", "") for m in data.get("models", [])]
            if modelos_disp:
                return True, f"Activa ({len(modelos_disp)} modelos disponibles)"
            return True, "Activa"
        elif resp.status_code in (401, 403):
            return False, f"Clave inválida o bloqueada (HTTP {resp.status_code})"
        elif resp.status_code == 429:
            return False, "Sin cuota disponible (HTTP 429)"
        else:
            return False, f"HTTP {resp.status_code}"
    except Exception as e:
        return False, f"Error de conexión: {str(e)[:60]}"


def clasificar_con_rotacion(ruta_imagen, prompt, lista_keys, indice_inicial, claves_agotadas):
    try:
        b64_data = preparar_imagen_base64(ruta_imagen)
    except Exception:
        return ruta_imagen, "REVISAR", "No se pudo leer imagen", "Error archivo"

    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": "image/jpeg", "data": b64_data}}
            ]
        }],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 512,
            "responseMimeType": "application/json"
        }
    }

    total_keys = len(lista_keys)
    url_base = "https://generativelanguage.googleapis.com/v1beta/models"
    ultimo_error = "Sin respuesta"

    for intento_global in range(2):
        for offset in range(total_keys):
            idx_key = (indice_inicial + offset) % total_keys
            api_key = lista_keys[idx_key]

            if api_key in claves_agotadas:
                continue

            for modelo in MODELOS_PERMITIDOS:
                url = f"{url_base}/{modelo}:generateContent?key={api_key.strip()}"
                try:
                    resp = requests.post(url, json=payload, timeout=30)

                    if resp.status_code == 200:
                        data = resp.json()
                        partes = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                        texto_final = ""
                        for p in partes:
                            if "text" in p and not p.get("thought", False):
                                texto_final = p["text"].strip()
                                break
                        if not texto_final and partes and "text" in partes[-1]:
                            texto_final = partes[-1]["text"].strip()

                        try:
                            limpio_json = texto_final.replace("```json", "").replace("```", "").strip()
                            obj = json.loads(limpio_json)
                            ruta_extraida = str(obj.get("ruta", "REVISAR")).strip()
                            analisis_ia = str(obj.get("analisis", "")).strip()
                            return ruta_imagen, ruta_extraida, f"Key #{idx_key + 1} ({modelo})", analisis_ia
                        except Exception:
                            lineas = [l.strip() for l in texto_final.splitlines() if l.strip()]
                            resultado = lineas[0].strip('"').strip("'") if lineas else "REVISAR"
                            return ruta_imagen, resultado, f"Key #{idx_key + 1} ({modelo})", "Respuesta texto"

                    elif resp.status_code in (401, 403):
                        claves_agotadas.add(api_key)
                        ultimo_error = f"Key #{idx_key + 1} inválida ({resp.status_code})"
                        break
                    elif resp.status_code == 429:
                        ultimo_error = f"Key #{idx_key + 1} límite por minuto (429)"
                        break
                    elif resp.status_code == 400:
                        return ruta_imagen, "REVISAR", f"Key #{idx_key + 1}", "Imagen no soportada (400)"
                    elif resp.status_code == 404:
                        ultimo_error = f"Modelo {modelo} no disponible (404)"
                        continue
                    else:
                        ultimo_error = f"HTTP {resp.status_code} en {modelo}"
                        break

                except requests.exceptions.Timeout:
                    ultimo_error = f"Tiempo agotado en {modelo}"
                    continue
                except Exception as e:
                    ultimo_error = f"Error red: {str(e)[:40]}"
                    continue

        if len(claves_agotadas) >= total_keys:
            return ruta_imagen, "TODAS_AGOTADAS", "Sin claves", "Todas las claves inválidas/agotadas"

        if intento_global == 0:
            time.sleep(10)

    return ruta_imagen, "SATURADO", "Reintentar", ultimo_error


def mover_sin_sobrescribir(origen, carpeta_destino):
    for item in os.listdir(carpeta_destino):
        if item.upper().startswith("NO APLICA"):
            try:
                os.remove(os.path.join(carpeta_destino, item))
            except Exception:
                pass

    nombre_archivo = os.path.basename(origen)
    destino = os.path.join(carpeta_destino, nombre_archivo)
    if os.path.exists(destino):
        base, ext = os.path.splitext(nombre_archivo)
        contador = 1
        while os.path.exists(destino):
            destino = os.path.join(carpeta_destino, f"{base}_{contador}{ext}")
            contador += 1
    shutil.move(origen, destino)


def obtener_fuente_gigante(tamano=175):
    rutas_fuentes = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf",
        "arialbd.ttf",
        "DejaVuSans-Bold.ttf"
    ]
    for ruta in rutas_fuentes:
        if os.path.exists(ruta):
            try:
                return ImageFont.truetype(ruta, tamano)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=tamano)
    except Exception:
        return ImageFont.load_default()


def rellenar_carpetas_vacias(carpeta_base, todas_subcarpetas):
    ruta_plantilla = os.path.join(carpeta_base, "NO APLICA.jpg")
    ancho, alto = 1280, 800
    img = Image.new("RGB", (ancho, alto), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([(25, 25), (ancho - 25, alto - 25)], outline=(220, 20, 20), width=14)

    font = obtener_fuente_gigante(185)
    for texto, pos_y in [("NO", int(alto * 0.28)), ("APLICA", int(alto * 0.65))]:
        bbox = draw.textbbox((0, 0), texto, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text(((ancho - tw) / 2, pos_y - th / 2), texto, fill=(220, 20, 20), font=font)

    img.save(ruta_plantilla, format="JPEG", quality=92)

    for subcarpeta in todas_subcarpetas:
        if len(os.listdir(subcarpeta)) == 0:
            shutil.copy2(ruta_plantilla, os.path.join(subcarpeta, "NO APLICA.jpg"))


def extraer_zip_seguro(archivo_zip, carpeta_destino):
    with zipfile.ZipFile(archivo_zip, "r") as zf:
        for miembro in zf.infolist():
            if miembro.is_dir():
                continue
            nombre_limpio = miembro.filename.replace("\\", "/")
            if "__MACOSX" in nombre_limpio or os.path.basename(nombre_limpio).startswith("."):
                continue

            ruta_salida = os.path.join(carpeta_destino, os.path.basename(nombre_limpio))
            if os.path.exists(ruta_salida):
                base, ext = os.path.splitext(os.path.basename(nombre_limpio))
                contador = 1
                while os.path.exists(ruta_salida):
                    ruta_salida = os.path.join(carpeta_destino, f"{base}_{contador}{ext}")
                    contador += 1

            with zf.open(miembro) as fuente, open(ruta_salida, "wb") as destino:
                shutil.copyfileobj(fuente, destino)


def renderizar_panel_futurista(contenedor, total_fotos, total_otros, conteos, archivo_actual=""):
    total_general = total_fotos + total_otros
    procesados = conteos["f17"] + conteos["mp"] + conteos["mant"] + conteos["rev"]
    porcentaje = int((procesados / total_general) * 100) if total_general > 0 else 0
    pendientes_ia = max(0, total_fotos - (conteos["f17"] + conteos["mant"] + conteos["rev"] + conteos["mp_foto"]))

    css = (
        "<style>"
        "@keyframes pulseGlow { 0% { box-shadow: 0 0 12px rgba(0, 240, 255, 0.35), inset 0 0 10px rgba(0, 240, 255, 0.2); } 50% { box-shadow: 0 0 28px rgba(0, 240, 255, 0.85), inset 0 0 18px rgba(0, 240, 255, 0.5); } 100% { box-shadow: 0 0 12px rgba(0, 240, 255, 0.35), inset 0 0 10px rgba(0, 240, 255, 0.2); } }"
        ".cyber-panel { background: radial-gradient(circle at center, #101b33 0%, #070b14 100%); border: 1px solid #1e3a5f; border-radius: 14px; padding: 22px; color: #e2e8f0; font-family: 'Segoe UI', sans-serif; margin-bottom: 16px; }"
        ".cyber-header { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid rgba(0, 240, 255, 0.2); padding-bottom: 10px; margin-bottom: 18px; }"
        ".cyber-title { color: #00f0ff; font-weight: 700; font-size: 15px; letter-spacing: 1px; text-transform: uppercase; }"
        ".cyber-status { color: #94a3b8; font-size: 13px; font-family: monospace; }"
        ".cyber-grid { display: grid; grid-template-columns: 1fr 150px 1.25fr; gap: 18px; align-items: center; }"
        ".cyber-col { display: flex; flex-direction: column; gap: 10px; }"
        ".cyber-card { background: rgba(15, 23, 42, 0.85); border: 1px solid #1e293b; border-left: 3px solid #00f0ff; border-radius: 8px; padding: 10px 14px; display: flex; justify-content: space-between; align-items: center; }"
        ".cyber-card.mp { border-left-color: #10b981; }"
        ".cyber-card.rev { border-left-color: #f59e0b; }"
        ".cyber-card-title { font-size: 13px; font-weight: 600; color: #f8fafc; }"
        ".cyber-card-sub { font-size: 11px; color: #64748b; }"
        ".cyber-badge { background: rgba(0, 240, 255, 0.15); color: #00f0ff; border: 1px solid rgba(0, 240, 255, 0.4); padding: 3px 10px; border-radius: 12px; font-weight: 700; font-size: 13px; }"
        ".cyber-badge.mp { background: rgba(16, 185, 129, 0.15); color: #34d399; border-color: rgba(16, 185, 129, 0.4); }"
        ".cyber-badge.rev { background: rgba(245, 158, 11, 0.15); color: #fbbf24; border-color: rgba(245, 158, 11, 0.4); }"
        ".cyber-core-wrap { display: flex; flex-direction: column; align-items: center; justify-content: center; }"
        ".cyber-core { width: 118px; height: 118px; border-radius: 50%; border: 3px solid #00f0ff; background: radial-gradient(circle, #0c2d48 0%, #061224 100%); display: flex; flex-direction: column; align-items: center; justify-content: center; animation: pulseGlow 2s infinite; }"
        ".cyber-core-label { font-size: 10px; color: #38bdf8; letter-spacing: 1.5px; font-weight: 700; }"
        ".cyber-core-pct { font-size: 25px; font-weight: 800; color: #ffffff; }"
        ".cyber-metrics { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 18px; }"
        ".cyber-metric-box { background: rgba(15, 23, 42, 0.6); border: 1px solid #1e293b; border-radius: 8px; padding: 10px; text-align: center; }"
        ".cyber-metric-val { font-size: 19px; font-weight: 700; color: #38bdf8; }"
        ".cyber-metric-lbl { font-size: 11px; color: #94a3b8; text-transform: uppercase; }"
        ".cyber-bar-bg { width: 100%; height: 6px; background: #1e293b; border-radius: 4px; margin-top: 14px; overflow: hidden; }"
        ".cyber-bar-fill { height: 100%; background: linear-gradient(90deg, #00f0ff, #10b981); transition: width 0.3s ease; }"
        "</style>"
    )

    html = (
        f"{css}"
        f"<div class='cyber-panel'>"
        f"<div class='cyber-header'>"
        f"<span class='cyber-title'>⚡ MOTOR DE CLASIFICACIÓN NEURONAL</span>"
        f"<span class='cyber-status'>{archivo_actual}</span>"
        f"</div>"
        f"<div class='cyber-grid'>"
        f"<div class='cyber-col'>"
        f"<div class='cyber-card'><div><div class='cyber-card-title'>📷 Fotos de sitio (IA)</div><div class='cyber-card-sub'>{total_fotos} fotos a clasificar</div></div><span class='cyber-badge'>{total_fotos}</span></div>"
        f"<div class='cyber-card mp'><div><div class='cyber-card-title'>📑 Videos, PDF y Excel</div><div class='cyber-card-sub'>{total_otros} arch. directos a MP</div></div><span class='cyber-badge mp'>{total_otros}</span></div>"
        f"</div>"
        f"<div class='cyber-core-wrap'><div class='cyber-core'><span class='cyber-core-label'>GEMINI IA</span><span class='cyber-core-pct'>{porcentaje}%</span></div></div>"
        f"<div class='cyber-col'>"
        f"<div class='cyber-card'><div><div class='cyber-card-title'>1. F17-CARPETA DE FOTOS</div><div class='cyber-card-sub'>29 subcarpetas técnicas</div></div><span class='cyber-badge'>{conteos['f17']}</span></div>"
        f"<div class='cyber-card mp'><div><div class='cyber-card-title'>2. FORMATOS MP</div><div class='cyber-card-sub'>Formatos + Videos/PDF/Excel</div></div><span class='cyber-badge mp'>{conteos['mp']}</span></div>"
        f"<div class='cyber-card'><div><div class='cyber-card-title'>3. MANTENIMIENTO PREVENTIVO</div><div class='cyber-card-sub'>30 actividades de campo</div></div><span class='cyber-badge'>{conteos['mant']}</span></div>"
        f"<div class='cyber-card rev'><div><div class='cyber-card-title'>0. PARA REVISAR</div><div class='cyber-card-sub'>Sin coincidencia / Sin cuota</div></div><span class='cyber-badge rev'>{conteos['rev']}</span></div>"
        f"</div>"
        f"</div>"
        f"<div class='cyber-metrics'>"
        f"<div class='cyber-metric-box'><div class='cyber-metric-lbl'>Clasificados</div><div class='cyber-metric-val'>{procesados}</div></div>"
        f"<div class='cyber-metric-box'><div class='cyber-metric-lbl'>Pendientes IA</div><div class='cyber-metric-val'>{pendientes_ia}</div></div>"
        f"<div class='cyber-metric-box'><div class='cyber-metric-lbl'>Avance Lote</div><div class='cyber-metric-val'>{porcentaje}%</div></div>"
        f"</div>"
        f"<div class='cyber-bar-bg'><div class='cyber-bar-fill' style='width: {porcentaje}%;'></div></div>"
        f"</div>"
    )
    contenedor.markdown(html, unsafe_allow_html=True)


def procesar_carpeta(carpeta_objetivo, lista_keys, hilos=4, rellenar_vacias=True, solo_revisar=False):
    st.session_state.detener_proceso = False
    mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, todas_subcarpetas = crear_estructura_carpetas(carpeta_objetivo)
    fotos, archivos_mp = [], []
    carpeta_revisar = os.path.join(carpeta_objetivo, "0. PARA REVISAR")

    if solo_revisar:
        if os.path.isdir(carpeta_revisar):
            for archivo in os.listdir(carpeta_revisar):
                ruta_completa = os.path.join(carpeta_revisar, archivo)
                if os.path.isfile(ruta_completa) and os.path.splitext(archivo)[1].lower() in EXTENSIONES_IMAGEN:
                    fotos.append(ruta_completa)
    else:
        for raiz, dirs, archivos in os.walk(carpeta_objetivo):
            if raiz == carpeta_objetivo:
                dirs[:] = [d for d in dirs if d not in CARPETAS_DESTINO and not d.startswith(".")]
            for archivo in archivos:
                if raiz == carpeta_objetivo and archivo.upper().startswith("NO APLICA"):
                    continue
                ruta_completa = os.path.join(raiz, archivo)
                ext = os.path.splitext(archivo)[1].lower()
                if ext in EXTENSIONES_IMAGEN:
                    fotos.append(ruta_completa)
                elif ext in EXTENSIONES_DIRECTO_MP:
                    archivos_mp.append(ruta_completa)

    conteos = {"f17": 0, "mp": 0, "mant": 0, "rev": 0, "mp_foto": 0}
    registros = []

    if not solo_revisar:
        carpeta_mp = os.path.join(carpeta_objetivo, "2. FORMATOS MP")
        for arch in archivos_mp:
            nombre_arch = os.path.basename(arch)
            mover_sin_sobrescribir(arch, carpeta_mp)
            conteos["mp"] += 1
            registros.append({
                "Archivo": nombre_arch,
                "Destino": "2. FORMATOS MP",
                "Modelo / Key": "Enrutamiento directo",
                "Análisis IA": "Video / PDF / Excel / Word"
            })

    total_fotos = len(fotos)
    total_otros = len(archivos_mp)

    col_stop, _ = st.columns([1, 3])
    if col_stop.button("🛑 Detener Proceso Ahora", type="secondary", use_container_width=True):
        st.session_state.detener_proceso = True

    panel_visual = st.empty()
    renderizar_panel_futurista(panel_visual, total_fotos, total_otros, conteos, "Iniciando motor IA...")

    if total_fotos > 0:
        prompt = construir_prompt()
        claves_agotadas = set()

        if len(lista_keys) == 1:
            hilos_efectivos = 1
            pausa_entre_fotos = 3.5
        else:
            hilos_efectivos = min(hilos, len(lista_keys) * 2)
            pausa_entre_fotos = 0.5

        with ThreadPoolExecutor(max_workers=hilos_efectivos) as executor:
            futuros = {}
            for idx_f, f in enumerate(fotos):
                fut = executor.submit(clasificar_con_rotacion, f, prompt, lista_keys, idx_f, claves_agotadas)
                futuros[fut] = f

            for futuro in as_completed(futuros):
                if st.session_state.detener_proceso:
                    executor.shutdown(wait=False, cancel_futures=True)
                    st.warning("🛑 Proceso detenido por el usuario. El avance hasta este punto ya quedó guardado en sus carpetas.")
                    break

                ruta_foto, ruta_ia, info, analisis = futuro.result()
                nombre = os.path.basename(ruta_foto)

                if ruta_ia == "TODAS_AGOTADAS":
                    st.error("Todas las API Keys ingresadas están inválidas o sin cuota.")
                    if not solo_revisar:
                        mover_sin_sobrescribir(ruta_foto, carpeta_revisar)
                    conteos["rev"] += 1
                    registros.append({"Archivo": nombre, "Destino": "0. PARA REVISAR", "Modelo / Key": info, "Análisis IA": analisis})
                    executor.shutdown(wait=False, cancel_futures=True)
                    break

                if ruta_ia == "SATURADO":
                    if not solo_revisar:
                        mover_sin_sobrescribir(ruta_foto, carpeta_revisar)
                    conteos["rev"] += 1
                    registros.append({"Archivo": nombre, "Destino": "0. PARA REVISAR", "Modelo / Key": info, "Análisis IA": analisis})
                else:
                    carpeta_final = buscar_carpeta_destino(
                        ruta_ia, mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, carpeta_revisar
                    )
                    if os.path.dirname(ruta_foto) != carpeta_final:
                        mover_sin_sobrescribir(ruta_foto, carpeta_final)
                    relativa = os.path.relpath(carpeta_final, carpeta_objetivo)
                    registros.append({"Archivo": nombre, "Destino": relativa, "Modelo / Key": info, "Análisis IA": analisis})

                    if relativa.startswith("1. F17"):
                        conteos["f17"] += 1
                    elif relativa.startswith("2. FORMATOS MP"):
                        conteos["mp"] += 1
                        conteos["mp_foto"] += 1
                    elif relativa.startswith("3. MANTENIMIENTO"):
                        conteos["mant"] += 1
                    else:
                        conteos["rev"] += 1

                renderizar_panel_futurista(panel_visual, total_fotos, total_otros, conteos, f"Analizando: {nombre}...")
                if pausa_entre_fotos > 0:
                    time.sleep(pausa_entre_fotos)

        if not st.session_state.detener_proceso:
            renderizar_panel_futurista(panel_visual, total_fotos, total_otros, conteos, "✅ Proceso completado")

    if rellenar_vacias and not st.session_state.detener_proceso:
        rellenar_carpetas_vacias(carpeta_objetivo, todas_subcarpetas)

    return registros, total_otros


# --- INTERFAZ WEB ---
st.title("📡 Ordenador Automático de Inspección Telecom")

en_nube = es_entorno_nube()

with st.container(border=True):
    st.subheader("🔑 Configuración de API Keys (Rotación Automática)")
    col_key, col_vel = st.columns([2, 1])

    with col_key:
        api_keys_texto = st.text_area(
            "Pega tus Gemini API Keys (una por línea si tienes 2, 3 o más):",
            value=os.getenv("GEMINI_API_KEY", ""),
            height=95,
            placeholder="AIzaSyClave1...\nAIzaSyClave2...\nAIzaSyClave3..."
        )
        lista_keys_actual = parsear_api_keys(api_keys_texto)

        col_btn_ver, col_info_keys = st.columns([1, 2])
        with col_btn_ver:
            verificar_btn = st.button("🔍 Verificar Claves", use_container_width=True)
        with col_info_keys:
            if lista_keys_actual:
                st.caption(f"✅ **{len(lista_keys_actual)} clave(s)** detectada(s) listas para rotar.")
            else:
                st.caption("⚠️ Pega al menos una clave de Google AI Studio.")

        if verificar_btn:
            if not lista_keys_actual:
                st.warning("Primero pega al menos una API Key.")
            else:
                for idx, k in enumerate(lista_keys_actual, start=1):
                    ok, msg = verificar_clave_individual(k)
                    if ok:
                        st.success(f"Clave #{idx} (`...{k[-4:]}`): {msg}")
                    else:
                        st.error(f"Clave #{idx} (`...{k[-4:]}`): {msg}")

    with col_vel:
        hilos_paralelos = st.slider(
            "Velocidad (con múltiples claves)",
            min_value=1,
            max_value=8,
            value=4,
            help="Con 1 clave gratuita se ajusta automáticamente para evitar error 429."
        )
        rellenar_no_aplica = st.checkbox("Rellenar carpetas vacías con 'NO APLICA.jpg'", value=True)
        st.caption(f"Soporte HEIC (iPhone): {'✅ Activo' if SOPORTE_HEIC else '⚠️ No instalado'}")

st.divider()

if not en_nube:
    tab_local, tab_nube = st.tabs(["💻 Carpeta Local en PC (Con selector Windows)", "☁️ Subir Archivos o ZIP (Hasta 10 GB)"])

    with tab_local:
        st.markdown("Selecciona o pega la carpeta de tu computadora para ordenar los archivos directamente en tu disco duro.")
        col_btn_dir, col_txt_dir = st.columns([1, 3])
        with col_btn_dir:
            if st.button("📂 Examinar Carpeta...", use_container_width=True):
                elegida = seleccionar_carpeta_windows()
                if elegida:
                    st.session_state.ruta_seleccionada_pc = elegida
        with col_txt_dir:
            ruta_local = st.text_input(
                "Ruta de la carpeta seleccionada:",
                value=st.session_state.ruta_seleccionada_pc,
                placeholder=r"C:\Inspecciones\Site_Lima_01",
                label_visibility="collapsed"
            )
            st.session_state.ruta_seleccionada_pc = ruta_local

        fotos_en_revisar = 0
        if ruta_local and os.path.isdir(ruta_local):
            carpeta_rev_check = os.path.join(ruta_local, "0. PARA REVISAR")
            if os.path.isdir(carpeta_rev_check):
                fotos_en_revisar = len([
                    f for f in os.listdir(carpeta_rev_check)
                    if os.path.splitext(f)[1].lower() in EXTENSIONES_IMAGEN
                ])

        col_act1, col_act2 = st.columns(2)
        btn_ordenar_local = col_act1.button("🚀 Ordenar Carpeta Local", type="primary", use_container_width=True)
        btn_reprocesar_rev = col_act2.button(
            f"🔄 Reprocesar 0. PARA REVISAR ({fotos_en_revisar} fotos)",
            disabled=(fotos_en_revisar == 0),
            use_container_width=True
        )

        if btn_ordenar_local or btn_reprocesar_rev:
            if not lista_keys_actual:
                st.error("⚠️ Ingresa al menos una Gemini API Key arriba antes de iniciar.")
            elif not ruta_local or not os.path.isdir(ruta_local):
                st.error("⚠️ La ruta ingresada no existe o no es una carpeta válida.")
            else:
                regs, n_mp = procesar_carpeta(
                    ruta_local,
                    lista_keys_actual,
                    hilos_paralelos,
                    rellenar_no_aplica,
                    solo_revisar=btn_reprocesar_rev
                )
                if regs:
                    st.dataframe(regs, use_container_width=True)

    with tab_nube:
        nombre_estacion_nube = st.text_input(
            "Nombre de la Estación / Site (Opcional - se toma del ZIP automáticamente):",
            placeholder="Ej: 1. Palmeras Mantenimiento"
        )
        archivos_subidos = st.file_uploader(
            "Selecciona fotos, videos, PDFs, Excel o paquetes .ZIP",
            accept_multiple_files=True,
            type=["zip", "jpg", "jpeg", "png", "webp", "bmp", "heic", "mp4", "mov", "avi", "pdf", "xlsx", "xls", "csv", "docx"]
        )
        if st.button("🚀 Clasificar y Generar ZIP", type="primary"):
            if not lista_keys_actual:
                st.error("⚠️ Ingresa al menos una Gemini API Key arriba antes de iniciar.")
            elif not archivos_subidos:
                st.warning("Sube al menos un archivo o ZIP primero.")
            else:
                nombre_base_zip = nombre_estacion_nube.strip()
                if not nombre_base_zip:
                    zips_subidos = [f.name for f in archivos_subidos if f.name.lower().endswith(".zip")]
                    if zips_subidos:
                        nombre_base_zip = os.path.splitext(zips_subidos[0])[0]
                    else:
                        nombre_base_zip = "Inspeccion_Telecom"

                tmp_dir = tempfile.mkdtemp()
                tmp_zip_out = tempfile.NamedTemporaryFile(delete=False, suffix=".zip").name

                with st.spinner("Extrayendo archivos comprimidos en disco temporal..."):
                    for up in archivos_subidos:
                        if up.name.lower().endswith(".zip"):
                            extraer_zip_seguro(up, tmp_dir)
                        else:
                            ruta_guardado = os.path.join(tmp_dir, up.name)
                            with open(ruta_guardado, "wb") as f:
                                f.write(up.getbuffer())

                regs, n_mp = procesar_carpeta(tmp_dir, lista_keys_actual, hilos_paralelos, rellenar_no_aplica)

                with st.spinner("Empaquetando carpetas finales..."):
                    with zipfile.ZipFile(tmp_zip_out, "w", zipfile.ZIP_STORED) as zf:
                        for raiz, dirs, files in os.walk(tmp_dir):
                            for d in dirs:
                                full_dir = os.path.join(raiz, d)
                                arc_dir = os.path.relpath(full_dir, tmp_dir) + "/"
                                zf.writestr(arc_dir, "")
                            for file in files:
                                if file == "NO APLICA.jpg" and raiz == tmp_dir:
                                    continue
                                full_path = os.path.join(raiz, file)
                                arcname = os.path.relpath(full_path, tmp_dir)
                                zf.write(full_path, arcname)

                if regs:
                    st.dataframe(regs, use_container_width=True)

                with open(tmp_zip_out, "rb") as f_zip:
                    st.download_button(
                        label=f"📥 Descargar {nombre_base_zip}_ORDENADO.zip",
                        data=f_zip,
                        file_name=f"{nombre_base_zip}_ORDENADO.zip",
                        mime="application/zip",
                        type="primary"
                    )
else:
    st.subheader("☁️ Subir Archivos o ZIP (Hasta 10 GB)")
    st.markdown("Sube uno o varios paquetes **.ZIP** (o fotos, videos, PDFs y Excel sueltos) y descarga la estructura ordenada.")
    nombre_estacion_nube = st.text_input(
        "Nombre de la Estación / Site (Opcional - si subes un ZIP conserva su nombre):",
        placeholder="Ej: 1. Palmeras Mantenimiento"
    )
    archivos_subidos = st.file_uploader(
        "Selecciona fotos, videos, PDFs, Excel o paquetes .ZIP",
        accept_multiple_files=True,
        type=["zip", "jpg", "jpeg", "png", "webp", "bmp", "heic", "mp4", "mov", "avi", "pdf", "xlsx", "xls", "csv", "docx"]
    )
    if st.button("🚀 Clasificar y Generar ZIP", type="primary"):
        if not lista_keys_actual:
            st.error("⚠️ Ingresa al menos una Gemini API Key arriba antes de iniciar.")
        elif not archivos_subidos:
            st.warning("Sube al menos un archivo o ZIP primero.")
        else:
            nombre_base_zip = nombre_estacion_nube.strip()
            if not nombre_base_zip:
                zips_subidos = [f.name for f in archivos_subidos if f.name.lower().endswith(".zip")]
                if zips_subidos:
                    nombre_base_zip = os.path.splitext(zips_subidos[0])[0]
                else:
                    nombre_base_zip = "Inspeccion_Telecom"

            tmp_dir = tempfile.mkdtemp()
            tmp_zip_out = tempfile.NamedTemporaryFile(delete=False, suffix=".zip").name

            with st.spinner("Extrayendo archivos comprimidos en disco temporal..."):
                for up in archivos_subidos:
                    if up.name.lower().endswith(".zip"):
                        extraer_zip_seguro(up, tmp_dir)
                    else:
                        ruta_guardado = os.path.join(tmp_dir, up.name)
                        with open(ruta_guardado, "wb") as f:
                            f.write(up.getbuffer())

            regs, n_mp = procesar_carpeta(tmp_dir, lista_keys_actual, hilos_paralelos, rellenar_no_aplica)

            with st.spinner("Empaquetando carpetas finales..."):
                with zipfile.ZipFile(tmp_zip_out, "w", zipfile.ZIP_STORED) as zf:
                    for raiz, dirs, files in os.walk(tmp_dir):
                        for d in dirs:
                            full_dir = os.path.join(raiz, d)
                            arc_dir = os.path.relpath(full_dir, tmp_dir) + "/"
                            zf.writestr(arc_dir, "")
                        for file in files:
                            if file == "NO APLICA.jpg" and raiz == tmp_dir:
                                continue
                            full_path = os.path.join(raiz, file)
                            arcname = os.path.relpath(full_path, tmp_dir)
                            zf.write(full_path, arcname)

            if regs:
                st.dataframe(regs, use_container_width=True)

            with open(tmp_zip_out, "rb") as f_zip:
                st.download_button(
                    label=f"📥 Descargar {nombre_base_zip}_ORDENADO.zip",
                    data=f_zip,
                    file_name=f"{nombre_base_zip}_ORDENADO.zip",
                    mime="application/zip",
                    type="primary"
                )

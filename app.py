# -*- coding: utf-8 -*-
import os
import shutil
import base64
import time
import json
import unicodedata
import requests
import io
import zipfile
import tempfile
import threading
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

# Modelos ordenados por estabilidad y velocidad en Google AI Studio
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
        "1. Personal con EPPs & Equipos utilizados | Foto de personal tecnico en campo con EPPs puestos y charla de 5 minutos, o mostrando equipos y herramientas utilizadas (telurometro, pinza amperimetrica, desarmadores, brujula, etc.). NO hojas impresas escaneadas.",
        "2. Altura de torre | Foto tomada de arriba hacia abajo o de abajo hacia arriba de la torre, incluyendo altura de torre + base, roldana superior e inferior.",
        "3. Medida de pedestal | Foto panoramica midiendo altura, largo y ancho del pedestal de torre.",
        "4. Limpieza de fanales | Fotos de limpieza de fanales de balizamiento y fotocelda.",
        "5. Limpieza de pozos | Fotos de limpieza de pozos a tierra, incluye pintado del pozo o tapa.",
        "6. Limpieza del site y Polimero | Fotos de limpieza de pisos, paredes, escalerilla, bastidores, polimero o PVC en torre.",
        "7. Trabajo en contador | Fotos panoramica, limpieza y medicion de contadores electricos.",
        "8. Aceitado en chapas y bisagras | Fotos de limpieza y aceitado de chapas y bisagras de todas las puertas en site.",
        "9. Validacion de diagrama unifilar de tableros | Foto de dibujo hecho en hoja del diagrama unifilar actual desde suministro hacia tableros incluyendo todas las llaves termomagneticas.",
        "10. Prueba de espesor | Fotos de medidor de espesor de pintura y galvanizado marcando valor en mils en varias partes de la torre.",
        "11. Prueba de adherencia | Fotos de corte en cuadricula, cinta cerrada y cinta abierta sobre pintura en varias partes de la torre.",
        "12. Limpieza y engrase de BT | Fotos del antes, raspado con espatula y despues engrasado de todas las barras de tierra en piso y torre.",
        "13. Mantenimiento de tableros | Fotos de limpieza con brocha y torqueo de pernos/borneras de todos los tableros en la estacion.",
        "14. Medicion de tableros | Fotos de mediciones con pinza de amperios (R, S, T) y voltaje (RS, RT, ST) en Interruptor General (I.G.) y salida de equipos o tablero operador.",
        "15. Limpieza de pedestal | Fotos de limpieza con escoba en pedestal y base de vientos o arriostres.",
        "16. Mantenimiento y medidas de equipos en piso | Fotos de mantenimiento de limpieza con escoba y medicion con wincha de todos los equipos en piso (ancho, largo y altura).",
        "17. Brujula | Fotos de brujula en mano/pata y escrito con plumon el azimut en la pata de torre.",
        "18. GPS | Fotos panoramica y de cerca a pantalla de GPS en base de torre donde se noten las coordenadas (grados, minutos y segundos).",
        "19. Altura de edificio | Fotos midiendo altura de edificio, altura de parapeto y altura de escalera de azotea.",
        "20. Uso de nivel | Foto panoramica de nivel de burbuja apoyado en montante de torre, torre ventada, mastil, autosoportada o monopolo.",
        "21. Aplicacion de spray | Foto aplicando spray anticorrosivo en accesorios de linea de vida, accesorios de vientos, grampas y grilletes oxidados.",
        "22. Soportes vacios en torre, mastil, altura y azimut | Fotos panoramica de tubo vacio, foto de medida de tubo, azimut y altura de eje de tubo de todos los soportes vacios.",
        "23. Vistas de las cordenadas de cada arista del site | Fotos panoramica de GPS en cada esquina de sala de equipos, escribiendo con plumon las letras A, B, C, D.",
        "24. Vistas de las medidas del perimetro del site | Fotos panoramica y de cerca de medida con wincha de ancho, largo y altura de sala de equipo.",
        "25. Mantenimiento de ramas y hojas del monopolo | Fotos de limpieza de ojos y cambio de cintillo de hojas en monopolo mimetizado.",
        "26. Mantenimiento de aires forzados y video de funcionamiento | Fotos de panoramica, limpieza, placas, medicion de inyector y extractor, fotos exterior de extractor y limpieza de rejilla.",
        "27. Altura soporte ocupados | Fotos panoramica de altura de eje de soportes ocupados con texto escrito indicando que operador y equipo esta en ese soporte.",
        "28. Vista de Azotea | Fotos panoramica de azotea de propietario por los 4 lados.",
        "29. Vista de Limpieza exterior 4 lados | Fotos de limpieza exterior retirando basura y maleza a 1.5 metros aprox. Fotos de antes y despues.",
        "30. Fotos del mtto de video camara | Fotos de limpieza de camara de seguridad, torque en tablero y verificacion de funcionamiento."
    ],
    "1. F17-CARPETA DE FOTOS": [
        "1. Caminos | Fotos de caminos, calles desde custodia hacia site, incluye caminata hacia cerro.",
        "2. Edificio & Cercos | Fotos panoramicas del edificio, fachada o cerco perimetrico del site por los 4 lados.",
        "3. Medidor & Tableros & Contadores | Fotos panoramicas generales de los tableros, suministros y contadores sin herramientas de intervencion.",
        "4. Accesos & Puertas | Fotos de acceso a edificio, puertas, escaleras, incluye llaves o candados.",
        "5. Base de torre & Linea de Vida | Fotos de pedestal de torre y base de vientos o arriostres por los 4 lados.",
        "6. Equipos en piso & Losas | Fotos panoramicos de gabinetes en piso, incluye plataforma, losas, modulos y GPS en piso.",
        "7. Sistema de puesta a tierra | Fotos de barras en piso y torre, cable de bajada de aterramiento, pararrayo y cable de bajada, pozos tierra y mediciones.",
        "8. Portacables & Escalerillas rack | Fotos de escalerilla portacables en piso y torre.",
        "9. Sistema de balizamiento | Fotos de fanales, fotocelda, cable vulcanizado y prueba de luz/funcionamiento.",
        "10. Equipos en torre | Fotos panoramico de antenas o equipos en torre, etiqueta, cables, inicio y fin de soportes, medicion de tubo y altura de equipo.",
        "11. Vista encima de torre | Fotos tomadas desde arriba de la torre hacia abajo por los 4 lados.",
        "12. Vista panoramica de torre | Fotos panoramico completo de torre incluyendo zoom de area de roldana por los 4 lados.",
        "13. Vista de site general | Fotos generales interiores de pisos, paredes, equipos, letrero, luminarias, tomacorrientes, techos y soportes.",
        "14. Transformadores & Postes | Fotos de postes de acometida y fotos de poste de transformador electrico incluyendo zoom a transformador.",
        "15. Vistas de 30 encima de torre cada foto SMB | Fotos panoramicas horizontales de horizonte tomadas desde arriba de torre (barrido cada 30 grados).",
        "16. Generadores | Fotos de generadores electricos, tanque de combustible y area de generador.",
        "17. Estado de torre | Fotos de cerca de angulos, perneria, prueba de torque, estado de pintura, verificando corrosion y faltantes en torre.",
        "18. Vista panoramica de la estacion por dentro y fuera | Fotos panoramicas de paredes de la estacion por dentro y por fuera por los 4 lados.",
        "19. Vista de ingreso de Fibra Optica, identificar Operador, abrir cajas de pase | Fotos de etiquetas de operador de fibra optica, cajas de pase abiertas, recorrido y camaras.",
        "20. Diagrama Unifilar desde Medidor hasta tableros | Dibujo en hoja de diagrama de recorrido desde suministro ATP hacia tablero ATP.",
        "21. Diagrama Unifilar de Tableros | Dibujo en hoja de diagrama de recorrido de suministro operador hacia tablero operador.",
        "22. Diagrama de traslado desde Provincia al site | Foto de hoja escrita con el recorrido de la ruta desde el custodio hacia el site, zonas puntuales y tiempo.",
        "23. Vista de concertina | Fotos verificando corrosion y cortes de alambre concertina, incluye reparacion antes y despues.",
        "24. Vista de buzones abiertos y cerrados | Fotos de buzones de concreto en suelo abiertos y cerrados con fibra optica, llave, candado y limpieza.",
        "25. Etiquetado de llaves y video de validacion | Fotos de llaves sueltas del manojo etiquetadas en el piso.",
        "26. Estado de polimero, pvc, persiana, radomo, etc | Fotos panoramica de paneles de polimero o PVC, perneria, empalmes y pintura.",
        "27. Vista de luminarias en poste, site, arqueta | Fotos de luminarias apagadas y prendidas en sala de equipos, poste o arqueta.",
        "28. Fotos de gestion ambiental | Fotos de charla ambiental y personal con EPPs, senalizacion ambiental, tachos y gestion de residuos.",
        "29. Fotos de cambio de bateria | Fotos de proceso de cambio de banco de baterias, medicion de bateria con multimetro y candado nuevo."
    ]
}

EXTENSIONES_IMAGEN = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic")
EXTENSIONES_DIRECTO_MP = (
    ".mp4", ".mov", ".avi", ".mkv", ".wmv", ".3gp",
    ".pdf",
    ".xlsx", ".xls", ".xlsm", ".csv",
    ".docx", ".doc"
)


def parsear_api_keys(texto_keys):
    if not texto_keys:
        return []
    raw = texto_keys.replace(",", "\n").replace(";", "\n").splitlines()
    keys = []
    for k in raw:
        limpia = k.strip().strip('"').strip("'")
        if limpia and limpia not in keys:
            keys.append(limpia)
    return keys


class GestorClavesAPI:
    def __init__(self, lista_keys):
        self.keys = lista_keys
        self.estados = {
            i: {"activa": True, "motivo": "Lista", "usos": 0, "cooldown_hasta": 0.0}
            for i in range(len(lista_keys))
        }
        self.indice_actual = 0
        self.lock = threading.Lock()

    def obtener_siguiente_key(self):
        while True:
            espera_minima = 0.0
            with self.lock:
                total = len(self.keys)
                if total == 0:
                    return None, None
                ahora = time.time()

                for offset in range(total):
                    idx = (self.indice_actual + offset) % total
                    info = self.estados[idx]
                    if info["activa"]:
                        if ahora >= info["cooldown_hasta"]:
                            self.indice_actual = (idx + 1) % total
                            info["usos"] += 1
                            return idx, self.keys[idx]
                        else:
                            restante = info["cooldown_hasta"] - ahora
                            if espera_minima == 0.0 or restante < espera_minima:
                                espera_minima = restante

                if espera_minima == 0.0:
                    return None, None

            time.sleep(min(espera_minima + 0.5, 10.0))

    def pausar_temporalmente(self, idx, segundos=12):
        with self.lock:
            if idx in self.estados and self.estados[idx]["activa"]:
                self.estados[idx]["cooldown_hasta"] = time.time() + segundos
                self.estados[idx]["motivo"] = f"Pausa cuota ({segundos}s)"

    def desactivar_key(self, idx, motivo):
        with self.lock:
            if idx in self.estados:
                self.estados[idx]["activa"] = False
                self.estados[idx]["motivo"] = motivo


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
        "2. FORMATOS MP -> Hoja impresa, escaneada o escrita con formatos administrativos o de seguridad firmados (PETAR, ATS, SCTR, Check List de EPPs/herramientas, registro de asistencia de charla de 5 minutos). NO diagramas unifilares ni fotos de personas en campo."
    ]
    for padre, subs in ESTRUCTURA.items():
        for s in subs:
            nombre_ruta, criterio = [x.strip() for x in s.split(" | ", 1)]
            opciones.append(f"{padre}/{nombre_ruta} -> {criterio}")
    lista_texto = "\n".join(opciones)

    return (
        "Eres un ingeniero supervisor de telecomunicaciones experto en auditorias de mantenimiento preventivo (MP) e inspecciones F17.\n"
        "Analiza la fotografia y clasificala en UNA sola ruta exacta de la siguiente lista oficial:\n\n"
        f"{lista_texto}\n\n"
        "REGLAS ESTRICTAS DE DESEMPATE:\n"
        "1. INTERVENCION vs INSPECCION PASIVA: Si ves manos, tecnicos, herramientas en uso (escoba, brocha, spray, espatula, pinza amperimetrica, telurometro, nivel de burbuja, brujula, wincha midiendo, medidor de espesor, cinta de adherencia) o texto escrito con plumon (azimut, letras A/B/C/D) -> va a '3. MANTENIMIENTO PREVENTIVO'.\n"
        "2. VISTAS GENERALES: Si es una toma general, panoramica de torre/edificio/tablero/equipos sin manos ni herramientas ejecutando limpieza o medicion -> va a '1. F17-CARPETA DE FOTOS'.\n"
        "3. DIAGRAMAS vs FORMATOS: Dibujos a mano alzada en hoja de recorridos electricos o rutas van a las subcarpetas de Diagrama en F17 o MP; formatos impresos firmados (PETAR, ATS, Check List) van a '2. FORMATOS MP'.\n"
        "4. Responde UNICAMENTE en formato JSON valido con dos claves exactas: "
        '{"analisis": "breve descripcion de lo que ves en 10 palabras", "ruta": "RUTA_EXACTA_DE_LA_LISTA"}. '
        "Si realmente no corresponde a ninguna categoria, usa 'REVISAR' en el campo ruta."
    )


def preparar_imagen_base64(ruta_imagen):
    if ruta_imagen.lower().endswith(".heic") and not SOPORTE_HEIC:
        raise RuntimeError("Falta pillow-heif")
    with Image.open(ruta_imagen) as img:
        img = img.convert("RGB")
        # 512px ligero para evitar timeouts de red en Streamlit Cloud
        img.thumbnail((512, 512))
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=75)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")


def extraer_json_respuesta(texto_crudo):
    limpio = texto_crudo.strip()
    if limpio.startswith("```"):
        lineas = [l for l in limpio.splitlines() if not l.strip().startswith("```")]
        limpio = "\n".join(lineas).strip()
    try:
        obj = json.loads(limpio)
        ruta = str(obj.get("ruta", "")).strip()
        analisis = str(obj.get("analisis", "")).strip()
        return ruta, analisis
    except Exception:
        lineas = [l.strip() for l in limpio.splitlines() if l.strip()]
        primera = lineas[0].strip('"').strip("'") if lineas else ""
        return primera, "Clasificacion directa"


def clasificar_con_rotacion(ruta_imagen, prompt, gestor_keys):
    try:
        b64_data = preparar_imagen_base64(ruta_imagen)
    except Exception as e:
        return ruta_imagen, "REVISAR", f"Error imagen: {e}", "-"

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

    url_base = "https://generativelanguage.googleapis.com/v1beta/models"
    ultimo_error = "Sin respuesta de red"

    for _ in range(4):
        idx_key, api_key = gestor_keys.obtener_siguiente_key()
        if api_key is None:
            return ruta_imagen, "SIN_CLAVES", "Todas las API Keys agotadas o invalidas", "-"

        etiqueta_key = f"Key #{idx_key + 1}"

        for modelo in MODELOS_PERMITIDOS:
            url = f"{url_base}/{modelo}:generateContent?key={api_key}"
            try:
                # Timeout de conexion 10s y lectura 30s
                resp = requests.post(url, json=payload, timeout=(10, 30))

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

                    if texto_final:
                        ruta_elegida, analisis_ia = extraer_json_respuesta(texto_final)
                        if ruta_elegida:
                            return ruta_imagen, ruta_elegida, analisis_ia, f"{modelo} ({etiqueta_key})"
                    break

                elif resp.status_code in (401, 403):
                    gestor_keys.desactivar_key(idx_key, f"Invalida ({resp.status_code})")
                    ultimo_error = f"{etiqueta_key} invalida ({resp.status_code})"
                    break

                elif resp.status_code == 429:
                    gestor_keys.pausar_temporalmente(idx_key, segundos=12)
                    ultimo_error = f"{etiqueta_key} limite por minuto (429)"
                    break

                elif resp.status_code == 404:
                    # El modelo no existe en esta cuenta, probar siguiente modelo de la lista
                    ultimo_error = f"Modelo {modelo} no disponible"
                    continue

                elif resp.status_code == 400:
                    return ruta_imagen, "REVISAR", "Imagen rechazada por API (400)", etiqueta_key

                else:
                    ultimo_error = f"HTTP {resp.status_code} en {modelo}"
                    time.sleep(2)
                    break

            except requests.exceptions.Timeout:
                ultimo_error = f"Timeout en {modelo} ({etiqueta_key})"
                continue
            except Exception as e:
                ultimo_error = f"Error conexion: {str(e)[:40]}"
                time.sleep(1)
                break

    return ruta_imagen, "SATURADO", ultimo_error, etiqueta_key if 'etiqueta_key' in locals() else "-"


def verificar_clave_individual(api_key):
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key.strip()}"
    try:
        resp = requests.get(url, timeout=(8, 15))
        if resp.status_code == 200:
            modelos_disp = [m.get("name", "").replace("models/", "") for m in resp.json().get("models", [])]
            compatibles = [m for m in MODELOS_PERMITIDOS if m in modelos_disp]
            info_m = ", ".join(compatibles[:2]) if compatibles else "Activa"
            return True, f"Activa ({info_m})"
        elif resp.status_code in (401, 403):
            return False, f"Clave invalida o sin permisos (HTTP {resp.status_code})"
        elif resp.status_code == 429:
            return False, "Cuota agotada temporalmente (HTTP 429)"
        else:
            return False, f"Error HTTP {resp.status_code}"
    except Exception as e:
        return False, f"Error de conexion: {str(e)[:60]}"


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


def obtener_fuente_grande(tamano=175):
    rutas_fuentes = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "arialbd.ttf"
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
    if not os.path.exists(ruta_plantilla):
        ancho, alto = 1200, 800
        img = Image.new("RGB", (ancho, alto), color=(255, 255, 255))
        draw = ImageDraw.Draw(img)
        draw.rectangle([25, 25, ancho - 25, alto - 25], outline=(225, 25, 25), width=14)
        font = obtener_fuente_grande(180)
        draw.text((ancho / 2, alto * 0.34), "NO", fill=(225, 25, 25), font=font, anchor="mm")
        draw.text((ancho / 2, alto * 0.66), "APLICA", fill=(225, 25, 25), font=font, anchor="mm")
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


def renderizar_panel_futurista(contenedor, total_fotos, total_otros, procesadas, c_f17, c_mp, c_mp_prev, c_rev, activo=True):
    total_general = total_fotos + total_otros
    completados_totales = procesadas + total_otros
    pct = int((completados_totales / total_general) * 100) if total_general > 0 else 100
    pendientes_ia = max(0, total_fotos - procesadas)

    pulso_css = "box-shadow: 0 0 28px rgba(0, 229, 255, 0.55); border-color: #00e5ff;" if activo else "box-shadow: 0 0 18px rgba(16, 185, 129, 0.45); border-color: #10b981;"
    estado_texto = "CLASIFICANDO" if activo else "COMPLETADO"
    color_estado = "#00e5ff" if activo else "#10b981"

    html_lines = [
        "<div style='background: linear-gradient(135deg, #070d19 0%, #0d172a 100%); border: 1px solid #1e293b; border-radius: 16px; padding: 22px; color: #f8fafc; font-family: sans-serif; margin: 14px 0;'>",
        "<div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; border-bottom: 1px solid #1e293b; padding-bottom: 12px;'>",
        "<div style='font-size: 13px; letter-spacing: 1.5px; color: #94a3b8; font-weight: 700;'>MOTOR NEURONAL DE CLASIFICACION TELECOM</div>",
        f"<div style='font-size: 12px; font-weight: 700; color: {color_estado}; background: rgba(0,229,255,0.08); padding: 4px 12px; border-radius: 20px; border: 1px solid {color_estado};'>● {estado_texto}</div>",
        "</div>",
        "<div style='display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px;'>",
        "<div style='flex: 1; min-width: 210px; display: flex; flex-direction: column; gap: 12px;'>",
        "<div style='background: #0f172a; border: 1px solid #1e3a5f; border-radius: 12px; padding: 14px; display: flex; justify-content: space-between; align-items: center;'>",
        "<div><div style='font-size: 13px; font-weight: 700; color: #e2e8f0;'>📷 Fotos de sitio (IA)</div><div style='font-size: 11px; color: #64748b;'>768px + JSON Vision</div></div>",
        f"<div style='background: #0284c7; color: #fff; font-weight: 800; font-size: 16px; padding: 4px 12px; border-radius: 8px;'>{total_fotos}</div>",
        "</div>",
        "<div style='background: #0f172a; border: 1px solid #1e3a5f; border-radius: 12px; padding: 14px; display: flex; justify-content: space-between; align-items: center;'>",
        "<div><div style='font-size: 13px; font-weight: 700; color: #e2e8f0;'>🎬 Videos, PDF y Excel</div><div style='font-size: 11px; color: #64748b;'>Directo a Formatos MP</div></div>",
        f"<div style='background: #0d9488; color: #fff; font-weight: 800; font-size: 16px; padding: 4px 12px; border-radius: 8px;'>{total_otros}</div>",
        "</div>",
        "</div>",
        "<div style='flex: 0.7; min-width: 150px; display: flex; flex-direction: column; align-items: center; justify-content: center;'>",
        f"<div style='width: 112px; height: 112px; border-radius: 50%; background: radial-gradient(circle, #0f2942 0%, #091326 100%); border: 2px solid; {pulso_css} display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center;'>",
        "<div style='font-size: 24px;'>🧠</div>",
        "<div style='font-size: 10px; font-weight: 800; letter-spacing: 1px; color: #38bdf8;'>GEMINI IA</div>",
        f"<div style='font-size: 15px; font-weight: 800; color: #ffffff;'>{pct}%</div>",
        "</div>",
        "</div>",
        "<div style='flex: 1.3; min-width: 240px; display: flex; flex-direction: column; gap: 10px;'>",
        "<div style='background: #0f172a; border: 1px solid #0284c7; border-radius: 10px; padding: 10px 14px; display: flex; justify-content: space-between; align-items: center;'>",
        "<div><div style='font-size: 12px; font-weight: 700; color: #38bdf8;'>1. F17 - CARPETA DE FOTOS</div><div style='font-size: 10px; color: #64748b;'>29 subcarpetas tecnicas</div></div>",
        f"<div style='font-size: 16px; font-weight: 800; color: #38bdf8;'>{c_f17}</div>",
        "</div>",
        "<div style='background: #0f172a; border: 1px solid #10b981; border-radius: 10px; padding: 10px 14px; display: flex; justify-content: space-between; align-items: center;'>",
        "<div><div style='font-size: 12px; font-weight: 700; color: #34d399;'>2. FORMATOS MP</div><div style='font-size: 10px; color: #64748b;'>Formatos, Videos, PDF y Excel</div></div>",
        f"<div style='font-size: 16px; font-weight: 800; color: #34d399;'>{c_mp}</div>",
        "</div>",
        "<div style='background: #0f172a; border: 1px solid #8b5cf6; border-radius: 10px; padding: 10px 14px; display: flex; justify-content: space-between; align-items: center;'>",
        "<div><div style='font-size: 12px; font-weight: 700; color: #a78bfa;'>3. MANTENIMIENTO PREVENTIVO</div><div style='font-size: 10px; color: #64748b;'>30 actividades de campo</div></div>",
        f"<div style='font-size: 16px; font-weight: 800; color: #a78bfa;'>{c_mp_prev}</div>",
        "</div>",
        "<div style='background: #0f172a; border: 1px solid #f59e0b; border-radius: 10px; padding: 10px 14px; display: flex; justify-content: space-between; align-items: center;'>",
        "<div><div style='font-size: 12px; font-weight: 700; color: #fbbf24;'>0. PARA REVISAR</div><div style='font-size: 10px; color: #64748b;'>Sin coincidencia / Sin cuota</div></div>",
        f"<div style='font-size: 16px; font-weight: 800; color: #fbbf24;'>{c_rev}</div>",
        "</div>",
        "</div>",
        "</div>",
        "<div style='display: flex; gap: 12px; margin-top: 18px;'>",
        f"<div style='flex: 1; background: #0f172a; border: 1px solid #1e293b; border-radius: 10px; padding: 10px; text-align: center;'><div style='font-size: 10px; color: #64748b; font-weight: 700;'>CLASIFICADOS</div><div style='font-size: 18px; font-weight: 800; color: #38bdf8;'>{completados_totales}</div></div>",
        f"<div style='flex: 1; background: #0f172a; border: 1px solid #1e293b; border-radius: 10px; padding: 10px; text-align: center;'><div style='font-size: 10px; color: #64748b; font-weight: 700;'>PENDIENTES IA</div><div style='font-size: 18px; font-weight: 800; color: #f8fafc;'>{pendientes_ia}</div></div>",
        f"<div style='flex: 1; background: #0f172a; border: 1px solid #1e293b; border-radius: 10px; padding: 10px; text-align: center;'><div style='font-size: 10px; color: #64748b; font-weight: 700;'>AVANCE LOTE</div><div style='font-size: 18px; font-weight: 800; color: #10b981;'>{pct}%</div></div>",
        "</div>",
        "<div style='width: 100%; height: 8px; background: #1e293b; border-radius: 6px; margin-top: 14px; overflow: hidden;'>",
        f"<div style='width: {pct}%; height: 100%; background: linear-gradient(90deg, #0284c7, #00e5ff, #10b981); transition: width 0.3s ease;'></div>",
        "</div>",
        "</div>"
    ]
    contenedor.markdown("".join(html_lines), unsafe_allow_html=True)


def procesar_carpeta(carpeta_objetivo, lista_keys, hilos=4, rellenar_vacias=True):
    mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, todas_subcarpetas = crear_estructura_carpetas(carpeta_objetivo)
    fotos, directos_mp = [], []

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
                directos_mp.append(ruta_completa)

    carpeta_formatos = os.path.join(carpeta_objetivo, "2. FORMATOS MP")
    for item in directos_mp:
        mover_sin_sobrescribir(item, carpeta_formatos)

    total_fotos = len(fotos)
    total_otros = len(directos_mp)
    c_f17 = 0
    c_mp = total_otros
    c_mp_prev = 0
    c_rev = 0
    completadas = 0

    panel_visual = st.empty()
    renderizar_panel_futurista(panel_visual, total_fotos, total_otros, 0, c_f17, c_mp, c_mp_prev, c_rev, activo=True)

    registros = []
    if total_fotos > 0:
        prompt = construir_prompt()
        carpeta_revisar = os.path.join(carpeta_objetivo, "0. PARA REVISAR")
        gestor_keys = GestorClavesAPI(lista_keys)

        # Si hay 1 sola clave, usar 1 hilo para evitar bloqueo por velocidad por minuto (RPM)
        hilos_efectivos = 1 if len(lista_keys) == 1 else min(hilos, len(lista_keys) * 2)

        with ThreadPoolExecutor(max_workers=hilos_efectivos) as executor:
            futuros = {executor.submit(clasificar_con_rotacion, f, prompt, gestor_keys): f for f in fotos}
            for futuro in as_completed(futuros):
                ruta_foto, ruta_ia, analisis_ia, info_modelo = futuro.result()
                nombre = os.path.basename(ruta_foto)
                completadas += 1

                if ruta_ia in ("SIN_CLAVES", "SATURADO"):
                    mover_sin_sobrescribir(ruta_foto, carpeta_revisar)
                    c_rev += 1
                    registros.append({
                        "Archivo": nombre,
                        "Destino": "0. PARA REVISAR (Sin cuota)",
                        "Análisis IA": analisis_ia,
                        "Modelo / Key": info_modelo
                    })
                else:
                    carpeta_final = buscar_carpeta_destino(
                        ruta_ia, mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, carpeta_revisar
                    )
                    mover_sin_sobrescribir(ruta_foto, carpeta_final)
                    relativa = os.path.relpath(carpeta_final, carpeta_objetivo)

                    if relativa.startswith("1. F17"):
                        c_f17 += 1
                    elif relativa.startswith("2. FORMATOS MP"):
                        c_mp += 1
                    elif relativa.startswith("3. MANTENIMIENTO"):
                        c_mp_prev += 1
                    else:
                        c_rev += 1

                    registros.append({
                        "Archivo": nombre,
                        "Destino": relativa,
                        "Análisis IA": analisis_ia,
                        "Modelo / Key": info_modelo
                    })

                renderizar_panel_futurista(
                    panel_visual, total_fotos, total_otros, completadas, c_f17, c_mp, c_mp_prev, c_rev, activo=True
                )

                # Pausa ligera de cortesia si solo hay 1 API Key
                if len(lista_keys) == 1 and completadas < total_fotos:
                    time.sleep(2.5)

    renderizar_panel_futurista(
        panel_visual, total_fotos, total_otros, completadas, c_f17, c_mp, c_mp_prev, c_rev, activo=False
    )

    if rellenar_vacias:
        rellenar_carpetas_vacias(carpeta_objetivo, todas_subcarpetas)

    return registros, total_otros


# --- INTERFAZ WEB ---
st.title("📡 Ordenador Automático de Inspección Telecom")

with st.container(border=True):
    st.subheader("🔑 Paso 1: Configura tus Claves API de Google Gemini (Rotación Automática)")
    col_key, col_btn = st.columns([4, 1], vertical_alignment="bottom")
    with col_key:
        texto_keys_input = st.text_area(
            "Pega 1, 2, 3 o más API Keys (una debajo de otra). Si una agota sus tokens, salta sola a la siguiente:",
            value=os.getenv("GEMINI_API_KEY", ""),
            height=95,
            placeholder="AIzaSyClave1...\nAIzaSyClave2...\nAIzaSyClave3..."
        )
    with col_btn:
        verificar_click = st.button("Verificar Claves", use_container_width=True)

    lista_claves_activas = parsear_api_keys(texto_keys_input)
    if lista_claves_activas:
        st.caption(f"Claves detectadas en lista: **{len(lista_claves_activas)}** (el sistema rotará automáticamente entre ellas)")

    if verificar_click:
        if not lista_claves_activas:
            st.warning("Pega al menos una API Key en el cuadro superior.")
        else:
            for idx, k in enumerate(lista_claves_activas, start=1):
                ok, msg = verificar_clave_individual(k)
                if ok:
                    st.success(f"Clave #{idx} (`{k[:8]}...`): {msg}")
                else:
                    st.error(f"Clave #{idx} (`{k[:8]}...`): {msg}")

with st.sidebar:
    st.header("Opciones Avanzadas")
    hilos_paralelos = st.slider(
        "Velocidad (Fotos simultáneas)",
        min_value=1,
        max_value=8,
        value=4,
        help="Con 1 clave usa 1 hilo automático para evitar bloqueo por minuto; con 2+ claves acelera en paralelo."
    )
    rellenar_no_aplica = st.checkbox("Rellenar carpetas vacías con 'NO APLICA.jpg'", value=True)
    st.info("Videos, PDFs, Excel y Word van directo a **2. FORMATOS MP** sin gastar tokens.")
    st.caption(f"Soporte HEIC (iPhone): {'✅ Activo' if SOPORTE_HEIC else '⚠️ No instalado'}")

st.subheader("📂 Paso 2: Selecciona cómo deseas ordenar tus archivos")
tab_nube, tab_local = st.tabs(["☁️ Subir Archivos o ZIP (Hasta 10 GB)", "💻 Carpeta Local en PC (Sin límite)"])

with tab_nube:
    st.markdown("Sube uno o varios **.ZIP** (o fotos, videos, PDFs, Excel sueltos) y descarga todo ordenado.")
    nombre_estacion_nube = st.text_input(
        "Nombre de la Estación / Site (Opcional - Si subes un ZIP se toma su nombre automáticamente):",
        placeholder="Ej. 1. Palmeras Mantenimiento"
    )
    archivos_subidos = st.file_uploader(
        "Selecciona tus archivos o paquetes ZIP",
        accept_multiple_files=True,
        type=[
            "zip", "jpg", "jpeg", "png", "webp", "bmp", "heic",
            "mp4", "mov", "avi", "mkv", "pdf", "xlsx", "xls", "csv", "docx"
        ]
    )
    if st.button("🚀 Clasificar y Generar ZIP", type="primary", use_container_width=True):
        if not lista_claves_activas:
            st.error("Debes pegar al menos una Gemini API Key en el Paso 1.")
        elif not archivos_subidos:
            st.warning("Sube al menos un archivo o paquete ZIP primero.")
        else:
            nombre_base_salida = nombre_estacion_nube.strip()
            if not nombre_base_salida:
                zips_subidos = [f.name for f in archivos_subidos if f.name.lower().endswith(".zip")]
                if zips_subidos:
                    nombre_base_salida = os.path.splitext(zips_subidos[0])[0]
                else:
                    nombre_base_salida = "Inspeccion_Telecom"

            for car in ['<', '>', ':', '"', '/', '\\', '|', '?', '*']:
                nombre_base_salida = nombre_base_salida.replace(car, "_")

            tmp_dir = tempfile.mkdtemp()
            tmp_zip_out = tempfile.NamedTemporaryFile(delete=False, suffix=".zip").name

            with st.spinner("Extrayendo y preparando archivos..."):
                for up in archivos_subidos:
                    if up.name.lower().endswith(".zip"):
                        extraer_zip_seguro(up, tmp_dir)
                    else:
                        ruta_guardado = os.path.join(tmp_dir, up.name)
                        with open(ruta_guardado, "wb") as f:
                            f.write(up.getbuffer())

            regs, n_directos = procesar_carpeta(tmp_dir, lista_claves_activas, hilos_paralelos, rellenar_no_aplica)

            with st.spinner("Empaquetando carpetas finales..."):
                with zipfile.ZipFile(tmp_zip_out, "w", zipfile.ZIP_STORED) as zf:
                    for raiz, dirs, files in os.walk(tmp_dir):
                        for d in dirs:
                            dir_full = os.path.join(raiz, d)
                            arc_dir = os.path.relpath(dir_full, tmp_dir) + "/"
                            zf.writestr(arc_dir, "")
                        for file in files:
                            if file == "NO APLICA.jpg" and raiz == tmp_dir:
                                continue
                            full_path = os.path.join(raiz, file)
                            arcname = os.path.relpath(full_path, tmp_dir)
                            zf.write(full_path, arcname)

            st.write(f"**Resumen:** {len(regs)} fotos analizadas | {n_directos} archivos (videos/PDF/Excel) enviados directo a `2. FORMATOS MP`")
            if regs:
                st.dataframe(regs, use_container_width=True)

            nombre_zip_final = f"{nombre_base_salida}_ORDENADO.zip"
            with open(tmp_zip_out, "rb") as f_zip:
                st.download_button(
                    label=f"📥 Descargar {nombre_zip_final}",
                    data=f_zip,
                    file_name=nombre_zip_final,
                    mime="application/zip",
                    use_container_width=True
                )

with tab_local:
    st.markdown("**Recomendado para lotes masivos en tu propia PC:** Ordena directo en tu disco duro sin subir archivos.")
    ruta_local = st.text_input("Ruta de la carpeta con fotos:", placeholder=r"C:\Inspecciones\Site_Lima_01")
    if st.button("🚀 Ordenar Carpeta Local", type="primary", use_container_width=True):
        if not lista_claves_activas:
            st.error("Debes pegar al menos una Gemini API Key en el Paso 1.")
        elif not ruta_local or not os.path.isdir(ruta_local):
            st.error("La ruta ingresada no existe o no es una carpeta válida.")
        else:
            regs, n_directos = procesar_carpeta(ruta_local, lista_claves_activas, hilos_paralelos, rellenar_no_aplica)
            st.write(f"**Resumen:** {len(regs)} fotos analizadas | {n_directos} archivos enviados directo a `2. FORMATOS MP`")
            if regs:
                st.dataframe(regs, use_container_width=True)

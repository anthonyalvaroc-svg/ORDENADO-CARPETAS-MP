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

# Detectar si corre en PC local o en la nube (Streamlit Cloud)
ES_NUBE = (
    os.getenv("STREAMLIT_SHARING_MODE") is not None
    or os.getenv("STREAMLIT_RUNTIME_ENV") == "cloud"
    or os.path.exists("/mount/src")
)

st.set_page_config(page_title="Ordenador Telecom IA", page_icon="📡", layout="wide")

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
        "3. Medida de pedestal | FOTO PANORAMICA DE ALTURA, LARGO Y ANCHO DEL PEDESTAL CON WINCHA",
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
        "14. Medicion de tableros | FOTOS DE MEDICIONES DE AMPERIOS (R, S, T) Y VOLTAJE (RS, RT, ST) CON PINZA EN I.G Y SALIDA DE EQUIPOS O TABLERO OPERADOR",
        "15. Limpieza de pedestal | FOTOS DE LIMPIEZA CON ESCOBA EN PEDESTAL Y BASE DE VIENTOS U ARRIOSTRES",
        "16. Mantenimiento y medidas de equipos en piso | FOTOS DE MANTENIMIENTO DE LIMPIEZA CON ESCOBA Y MEDICION CON WINCHA DE TODOS LOS EQUIPOS EN PISO (ANCHO, LARGO Y ALTURA)",
        "17. Brujula | FOTOS DE BRUJULA Y ESCRITO CON PLUMON EL AZIMUT EN LA PATA DE TORRE",
        "18. GPS | FOTOS PANORAMICA Y DE CERCA A GPS EN BASE DE TORRE, QUE SE NOTE LAS COORDENADAS (GRADOS, MINUTOS Y SEGUNDOS)",
        "19. Altura de edificio | FOTOS MIDIENDO ALTURA EDIFICIO, ALTURA PARAPETO, ALTURA ESCALERA AZOTEA",
        "20. Uso de nivel | FOTO PANORAMICA DE NIVEL DE BURBUJA EN MONTANTE DE TORRE, EN TORRE VENTADA, MASTIL Y AUTOSOPORTADA, MONOPOLO",
        "21. Aplicacion de spray | FOTO APLICACION DE SPRAY ANTICORROSIVO EN ACCESORIOS DE LINEA DE VIDA, ACCESORIOS DE VIENTOS, GRAMPAS Y GRILLETES SI ESTAN OXIDADOS",
        "22. Soportes vacios en torre, mastil, altura y azimut | FOTOS PANORAMICA DE TUBO, FOTO DE MEDIDA DE TUBO, AZIMUT, ALTURA EJE DE TUBO DE TODOS LOS SOPORTES VACIOS",
        "23. Vistas de las cordenadas de cada arista del site | FOTOS PANORAMICA DE GPS EN CADA ESQUINA DE SALA EQUIPOS, ESCRIBIR CON PLUMON A, B, C, D",
        "24. Vistas de las medidas del perimetro del site | FOTOS PANORAMICA Y CERCA DE MEDIDA DE WINCHA DE ANCHO, LARGO Y ALTURA DE SALA DE EQUIPO",
        "25. Mantenimiento de ramas y hojas del monopolo | FOTOS DE LIMPIEZA DE OJOS Y CAMBIO DE CINTILLO DE HOJAS EN MONOPOLO MIMETIZADO SI APLICA",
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
        "7. Sistema de puesta a tierra | FOTOS DE BARRAS EN PISO Y TORRE, CABLE DE BAJADA DE ATERRAMIENTO, PARARRAYO Y CABLE DE BAJADA, POZOS TIERRA LIMPIEZA Y MEDICIONES",
        "8. Portacables & Escalerillas rack | FOTOS DE ESCALERILLA PORTACABLES EN PISO Y TORRE",
        "9. Sistema de balizamiento | FOTOS DE FANALES, FOTOCELDA, CABLE VULCANIZADO, LIMPIEZA DE FANALES Y PRUEBA DE FUNCIONAMIENTO",
        "10. Equipos en torre | FOTOS PANORAMICO DE EQUIPOS, ETIQUETA, CABLES, INICIO Y FIN DE SOPORTES, MEDICION DE TUBO, ALTURA DE EQUIPO",
        "11. Vista encima de torre | FOTOS TOMADAS DESDE ENCIMA DE TORRES HACIA ABAJO POR LOS 4 LADOS",
        "12. Vista panoramica de torre | FOTOS PANORAMICO DE TORRE INCLUYE ZOOM DE AREA DE ROLDANA POR LOS 4 LADOS",
        "13. Vista de site general | FOTOS GENERALES, PISOS, PAREDES, EQUIPOS, LETRERO, LUMINARIAS, TOMACORRIENTES, TECHOS, SOPORTES",
        "14. Transformadores & Postes | FOTOS DE POSTES DE COMETIDA, FOTOS DE POSTE DE TRANSFORMADOR INCLUYE ZOOM A TRANSFORMADOR",
        "15. Vistas de 30 encima de torre cada foto SMB | FOTOS EN HORIZONTAL 12 FOTOS CADA 30 GRADOS, FOTOS BARRIDO 0 A 180 Y 180 A 360 (3 RONDAS)",
        "16. Generadores | FOTOS DE GENERADORES, TANQUE COMBUSTIBLE, FOTOS DE AREA DE GENERADOR",
        "17. Estado de torre | FOTOS DE ANGULOS, PERNERIA Y PRUEBA DE TORQUE, ESTADO DE PINTURA, VERIFICAR CORROSION Y FALTANTES",
        "18. Vista panoramica de la estacion por dentro y fuera | FOTOS PANORAMICAS DE PAREDES POR DENTRO Y FUERA POR 4 LADOS",
        "19. Vista de ingreso de Fibra Optica, identificar Operador, abrir cajas de pase | FOTOS ETIQUETAR OPERADOR FIBRA OPTICA, FOTOS DE RECORRIDO, CAMARAS, CAJAS DE PASE ABIERTAS",
        "20. Diagrama Unifilar desde Medidor hasta tableros | DIBUJAR DIAGRAMA DE RECORRIDO DE SUMINISTRO ATP HACIA TABLERO ATP",
        "21. Diagrama Unifilar de Tableros | DIBUJAR DIAGRAMA DE RECORRIDO DE SUMINISTRO OPERADOR HACIA TABLERO OPERADOR",
        "22. Diagrama de traslado desde Provincia al site | ESCRIBIR EL RECORRIDO DE LA RUTA DESDE EL CUSTODIO HACIA EL SITE, ZONAS PUNTUALES Y TIEMPO",
        "23. Vista de concertina | FOTOS VERIFICAR CORROSION Y CORTADO DE CONCERTINA, INCLUYE REPARAR CONCERTINA, FOTO ANTES Y DESPUES",
        "24. Vista de buzones abiertos y cerrados | FOTOS DE BUZONES ABIERTO Y CERRADO, FIBRA OPTICA, LLAVE Y CANDADO, LIMPIEZA DE BUZONES",
        "25. Etiquetado de llaves y video de validacion | FOTOS DE LLAVES SUELTAS DEL MANOJO Y ETIQUETADO EN PISO",
        "26. Estado de polimero, pvc, persiana, radomo, etc | FOTOS PANORAMICA DE POLIMERO O PVC, PERNERIA, EMPALMES, PINTURA",
        "27. Vista de luminarias en poste, site, arqueta | FOTOS DE LUMINARIAS APAGADAS Y PRENDIDAS EN SALA EQUIPOS Y POSTE SI APLICA",
        "28. Fotos de gestion ambiental | FOTOS DE CHARLA Y PERSONAL CON EPPS, SENALIZACION Y GESTION DE RESIDUOS, USO DE EPPS DE TECNICO",
        "29. Fotos de cambio de bateria | FOTOS DE PROCESO DE CAMBIO DE BATERIA, MEDICION DE BATERIA CON MULTIMETRO, CANDADO NUEVO"
    ]
}

EXTENSIONES_IMAGEN = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic")
EXTENSIONES_DIRECTO_MP = (
    ".mp4", ".mov", ".avi", ".mkv", ".wmv", ".3gp",
    ".pdf",
    ".xlsx", ".xls", ".xlsm", ".csv",
    ".docx", ".doc"
)


def seleccionar_carpeta_windows():
    """Abre el selector nativo de carpetas de Windows/OS cuando corre en PC local."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.wm_attributes("-topmost", 1)
        ruta = filedialog.askdirectory(master=root, title="Selecciona la carpeta con las fotos del Site")
        root.destroy()
        return ruta
    except Exception:
        return ""


def normalizar_texto(texto):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return " ".join(texto.lower().strip().split())


def parsear_api_keys(texto_keys):
    if not texto_keys:
        return []
    lineas = texto_keys.replace(",", "\n").replace(";", "\n").splitlines()
    claves = []
    for l in lineas:
        k = l.strip().strip('"').strip("'")
        if k and k not in claves:
            claves.append(k)
    return claves


def probar_api_key(api_key):
    url_models = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key.strip()}"
    try:
        resp_m = requests.get(url_models, timeout=15)
        if resp_m.status_code == 200:
            modelos_disp = [
                m.get("name", "").replace("models/", "")
                for m in resp_m.json().get("models", [])
            ]
            compatibles = [m for m in MODELOS_PERMITIDOS if m in modelos_disp]
            if compatibles:
                return True, f"Activa y lista (Modelos: {', '.join(compatibles)})"
            return True, "Clave válida (usará modelo disponible)"
        elif resp_m.status_code in (400, 401, 403):
            msg = resp_m.json().get("error", {}).get("message", "Clave inválida o sin permisos")
            return False, f"Rechazada ({resp_m.status_code}): {msg[:90]}"
        elif resp_m.status_code == 429:
            return False, "Cuota agotada (429)"
        return False, f"Error HTTP {resp_m.status_code}"
    except requests.exceptions.Timeout:
        return False, "Tiempo de espera agotado al conectar con Google"
    except Exception as e:
        return False, f"Error de conexión: {str(e)[:80]}"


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
        "2. FORMATOS MP -> Hoja impresa/escrita o escaneada de formatos administrativos o de seguridad firmados: PETAR, ATS, SCTR, Check List de EPPs/herramientas, registro de asistencia de charla de 5 minutos. NO diagramas unifilares ni fotos de personas en campo."
    ]
    for padre, subs in ESTRUCTURA.items():
        for s in subs:
            nombre_ruta, criterio = [x.strip() for x in s.split(" | ", 1)]
            opciones.append(f"{padre}/{nombre_ruta} -> {criterio}")
    lista_texto = "\n".join(opciones)
    return (
        "Eres un ingeniero supervisor de telecomunicaciones experto en auditorias de sitios celulares.\n"
        "Analiza la imagen y clasificala en UNA sola ruta exacta de la lista:\n\n"
        f"{lista_texto}\n\n"
        "REGLAS DE DESEMPATE:\n"
        "1. INTERVENCION VS INSPECCION: Si ves manos, tecnicos trabajando, herramientas (escoba, brocha, spray, espatula, pinza amperimetrica, telurómetro, nivel, brujula, wincha, medidor de espesor, cinta de adherencia) o texto escrito con plumon en la estructura (azimut, A/B/C/D) -> va a '3. MANTENIMIENTO PREVENTIVO'. Si es una toma general/panoramica sin manos ni herramientas ejecutando trabajo -> va a '1. F17-CARPETA DE FOTOS'.\n"
        "2. FORMATOS VS DIAGRAMAS: Hojas impresas/firmadas (PETAR, ATS, SCTR, Check List) -> '2. FORMATOS MP'. Dibujos hechos a mano alzada en cuaderno/hoja de tableros o rutas -> van a las carpetas de Diagrama Unifilar o Diagrama de traslado en F17 o MP.\n"
        "3. Responde UNICAMENTE un JSON valido con este formato exacto:\n"
        '{"analisis": "breve descripcion de lo que ves", "ruta": "RUTA_EXACTA_DE_LA_LISTA"}'
    )


def preparar_imagen_base64(ruta_imagen):
    if ruta_imagen.lower().endswith(".heic") and not SOPORTE_HEIC:
        raise RuntimeError("Falta pillow-heif")
    with Image.open(ruta_imagen) as img:
        img = img.convert("RGB")
        img.thumbnail((512, 512))
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=75)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")


def clasificar_con_rotacion(ruta_imagen, prompt, lista_keys, indice_inicio, claves_agotadas):
    try:
        b64_data = preparar_imagen_base64(ruta_imagen)
    except Exception:
        return ruta_imagen, "REVISAR", "Error al leer imagen", "-"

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

    for ronda in range(2):
        for offset in range(total_keys):
            idx_key = (indice_inicio + offset) % total_keys
            api_key = lista_keys[idx_key]

            if api_key in claves_agotadas:
                continue

            for modelo in MODELOS_PERMITIDOS:
                url = f"{url_base}/{modelo}:generateContent?key={api_key.strip()}"
                try:
                    resp = requests.post(url, json=payload, timeout=35)
                    if resp.status_code != 200:
                        if resp.status_code in (401, 403):
                            claves_agotadas.add(api_key)
                            ultimo_error = f"Key #{idx_key + 1} inválida ({resp.status_code})"
                            break
                        elif resp.status_code == 429:
                            ultimo_error = f"Límite por minuto (429) en Key #{idx_key + 1}"
                            if total_keys == 1:
                                time.sleep(12)
                                continue
                            break
                        elif resp.status_code == 400:
                            return ruta_imagen, "REVISAR", "Imagen no procesable (400)", f"Key #{idx_key + 1}"
                        else:
                            ultimo_error = f"HTTP {resp.status_code} en {modelo}"
                            continue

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
                        try:
                            limpio_json = texto_final.replace("```json", "").replace("```", "").strip()
                            obj = json.loads(limpio_json)
                            ruta_extraida = obj.get("ruta", "REVISAR").strip()
                            analisis = obj.get("analisis", "Clasificado por IA").strip()
                            return ruta_imagen, ruta_extraida, analisis, f"{modelo} (Key #{idx_key + 1})"
                        except Exception:
                            lineas = [l.strip() for l in texto_final.splitlines() if l.strip()]
                            resultado = lineas[0].strip('"').strip("'") if lineas else "REVISAR"
                            return ruta_imagen, resultado, "Respuesta directa", f"{modelo} (Key #{idx_key + 1})"

                except requests.exceptions.Timeout:
                    ultimo_error = f"Tiempo agotado en {modelo}"
                    continue
                except Exception as e:
                    ultimo_error = f"Error red: {str(e)[:45]}"
                    continue

        if total_keys == 1 and len(claves_agotadas) == 0 and ronda == 0:
            time.sleep(10)

    if len(claves_agotadas) >= total_keys:
        return ruta_imagen, "TODAS_AGOTADAS", "Todas las API Keys agotadas/inválidas", "-"

    return ruta_imagen, "SATURADO", ultimo_error, "-"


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


def crear_imagen_no_aplica(ruta_destino):
    img = Image.new("RGB", (1200, 800), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([30, 30, 1170, 770], outline=(220, 25, 25), width=16)

    font = None
    rutas_fuentes = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        "arialbd.ttf"
    ]
    for rf in rutas_fuentes:
        if os.path.exists(rf):
            try:
                font = ImageFont.truetype(rf, 175)
                break
            except Exception:
                pass

    if font is None:
        try:
            font = ImageFont.load_default(size=150)
        except Exception:
            font = ImageFont.load_default()

    for texto, y_pos in [("NO", 180), ("APLICA", 420)]:
        bbox = draw.textbbox((0, 0), texto, font=font)
        ancho_texto = bbox[2] - bbox[0]
        x_pos = max(50, (1200 - ancho_texto) // 2)
        draw.text((x_pos, y_pos), texto, fill=(220, 25, 25), font=font)

    img.save(ruta_destino, format="JPEG", quality=92)


def rellenar_carpetas_vacias(carpeta_base, todas_subcarpetas):
    ruta_plantilla = os.path.join(carpeta_base, "NO APLICA.jpg")
    crear_imagen_no_aplica(ruta_plantilla)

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


def renderizar_panel_futurista(contenedor, total_fotos, total_otros, procesadas, cnt_f17, cnt_mp, cnt_prev, cnt_rev, estado_txt):
    pct = int((procesadas / total_fotos) * 100) if total_fotos > 0 else 100
    pendientes = max(0, total_fotos - procesadas)

    html = (
        '<style>'
        '@keyframes pulseGlow {0% {box-shadow: 0 0 12px rgba(0,229,255,0.4);} 50% {box-shadow: 0 0 28px rgba(0,229,255,0.9);} 100% {box-shadow: 0 0 12px rgba(0,229,255,0.4);}}'
        '.cyber-box {background: linear-gradient(135deg, #090d16 0%, #10192b 100%); border: 1px solid #1e3a5f; border-radius: 14px; padding: 20px; color: #e2e8f0; font-family: sans-serif; margin-bottom: 16px;}'
        '.cyber-header {display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #1e3a5f; padding-bottom: 10px; margin-bottom: 18px;}'
        '.cyber-grid {display: grid; grid-template-columns: 1fr auto 1.2fr; gap: 16px; align-items: center;}'
        '.node-card {background: rgba(15,23,42,0.85); border: 1px solid #26466d; border-radius: 10px; padding: 12px 16px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center;}'
        '.node-active {border-color: #00e5ff; box-shadow: 0 0 10px rgba(0,229,255,0.2);}'
        '.ai-core {width: 125px; height: 125px; border-radius: 50%; background: radial-gradient(circle, #0f2942 0%, #070d19 75%); border: 3px solid #00e5ff; display: flex; flex-direction: column; justify-content: center; align-items: center; animation: pulseGlow 2s infinite; margin: 0 auto;}'
        '.badge {background: #00e5ff; color: #050a14; font-weight: 800; padding: 3px 10px; border-radius: 20px; font-size: 13px;}'
        '.badge-green {background: #10b981; color: #050a14;}'
        '.badge-amber {background: #f59e0b; color: #050a14;}'
        '.stats-row {display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 16px;}'
        '.stat-pill {background: #0b1220; border: 1px solid #1e3a5f; border-radius: 8px; padding: 10px; text-align: center;}'
        '.progress-track {width: 100%; height: 10px; background: #0f172a; border-radius: 999px; overflow: hidden; margin-top: 14px; border: 1px solid #1e3a5f;}'
        '.progress-fill {height: 100%; background: linear-gradient(90deg, #00e5ff, #10b981); transition: width 0.3s ease;}'
        '</style>'
        '<div class="cyber-box">'
        '<div class="cyber-header">'
        '<div><span style="color:#00e5ff; font-weight:700; letter-spacing:1px;">⚡ MOTOR DE CLASIFICACIÓN NEURONAL</span></div>'
        f'<div style="font-size:13px; color:#94a3b8;">{estado_txt}</div>'
        '</div>'
        '<div class="cyber-grid">'
        '<div>'
        '<div class="node-card node-active">'
        f'<div><div style="font-weight:700; color:#f8fafc;">📷 Fotos de sitio (IA)</div><div style="font-size:12px; color:#94a3b8;">{total_fotos} fotos a clasificar</div></div>'
        f'<span class="badge">{total_fotos}</span>'
        '</div>'
        '<div class="node-card">'
        f'<div><div style="font-weight:700; color:#f8fafc;">📑 Videos, PDF y Excel</div><div style="font-size:12px; color:#94a3b8;">{total_otros} arch. directos a MP</div></div>'
        f'<span class="badge badge-green">{total_otros}</span>'
        '</div>'
        '</div>'
        '<div style="text-align:center;">'
        '<div class="ai-core">'
        '<div style="font-size:11px; color:#00e5ff; font-weight:700; letter-spacing:1px;">GEMINI IA</div>'
        f'<div style="font-size:26px; font-weight:800; color:#ffffff;">{pct}%</div>'
        '</div>'
        '</div>'
        '<div>'
        f'<div class="node-card {"node-active" if cnt_f17 > 0 else ""}">'
        '<div><div style="font-weight:700; font-size:13px;">1. F17-CARPETA DE FOTOS</div><div style="font-size:11px; color:#94a3b8;">29 subcarpetas técnicas</div></div>'
        f'<span class="badge">{cnt_f17}</span>'
        '</div>'
        f'<div class="node-card {"node-active" if cnt_mp > 0 else ""}">'
        '<div><div style="font-weight:700; font-size:13px;">2. FORMATOS MP</div><div style="font-size:11px; color:#94a3b8;">Formatos + Videos/PDF/Excel</div></div>'
        f'<span class="badge badge-green">{cnt_mp}</span>'
        '</div>'
        f'<div class="node-card {"node-active" if cnt_prev > 0 else ""}">'
        '<div><div style="font-weight:700; font-size:13px;">3. MANTENIMIENTO PREVENTIVO</div><div style="font-size:11px; color:#94a3b8;">30 actividades de campo</div></div>'
        f'<span class="badge">{cnt_prev}</span>'
        '</div>'
        f'<div class="node-card {"node-active" if cnt_rev > 0 else ""}">'
        '<div><div style="font-weight:700; font-size:13px;">0. PARA REVISAR</div><div style="font-size:11px; color:#94a3b8;">Sin coincidencia / Sin cuota</div></div>'
        f'<span class="badge badge-amber">{cnt_rev}</span>'
        '</div>'
        '</div>'
        '</div>'
        '<div class="stats-row">'
        f'<div class="stat-pill"><div style="font-size:11px; color:#94a3b8;">CLASIFICADOS</div><div style="font-size:18px; font-weight:800; color:#38bdf8;">{procesadas}</div></div>'
        f'<div class="stat-pill"><div style="font-size:11px; color:#94a3b8;">PENDIENTES IA</div><div style="font-size:18px; font-weight:800; color:#f8fafc;">{pendientes}</div></div>'
        f'<div class="stat-pill"><div style="font-size:11px; color:#94a3b8;">AVANCE LOTE</div><div style="font-size:18px; font-weight:800; color:#10b981;">{pct}%</div></div>'
        '</div>'
        '<div class="progress-track">'
        f'<div class="progress-fill" style="width:{pct}%;"></div>'
        '</div>'
        '</div>'
    )
    contenedor.markdown(html, unsafe_allow_html=True)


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

    carpeta_mp = os.path.join(carpeta_objetivo, "2. FORMATOS MP")
    for item_mp in directos_mp:
        mover_sin_sobrescribir(item_mp, carpeta_mp)

    prompt = construir_prompt()
    carpeta_revisar = os.path.join(carpeta_objetivo, "0. PARA REVISAR")
    registros = []
    total_fotos = len(fotos)
    total_otros = len(directos_mp)

    cnt_f17, cnt_mp, cnt_prev, cnt_rev = 0, total_otros, 0, 0
    panel = st.empty()
    renderizar_panel_futurista(
        panel, total_fotos, total_otros, 0, cnt_f17, cnt_mp, cnt_prev, cnt_rev, "Iniciando motores IA..."
    )

    if total_fotos > 0:
        completadas = 0
        claves_agotadas = set()
        hilos_efectivos = 1 if len(lista_keys) == 1 else min(hilos, len(lista_keys) * 2)

        with ThreadPoolExecutor(max_workers=hilos_efectivos) as executor:
            futuros = {
                executor.submit(clasificar_con_rotacion, f, prompt, lista_keys, idx, claves_agotadas): f
                for idx, f in enumerate(fotos)
            }
            for futuro in as_completed(futuros):
                ruta_foto, ruta_ia, analisis, info_modelo = futuro.result()
                nombre = os.path.basename(ruta_foto)
                completadas += 1

                if ruta_ia in ("TODAS_AGOTADAS", "SATURADO"):
                    mover_sin_sobrescribir(ruta_foto, carpeta_revisar)
                    cnt_rev += 1
                    registros.append({
                        "Archivo": nombre,
                        "Destino": "0. PARA REVISAR (Sin cuota / Red)",
                        "Análisis IA": analisis,
                        "Modelo / Key": info_modelo
                    })
                else:
                    carpeta_final = buscar_carpeta_destino(
                        ruta_ia, mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, carpeta_revisar
                    )
                    mover_sin_sobrescribir(ruta_foto, carpeta_final)
                    relativa = os.path.relpath(carpeta_final, carpeta_objetivo)
                    registros.append({
                        "Archivo": nombre,
                        "Destino": relativa,
                        "Análisis IA": analisis,
                        "Modelo / Key": info_modelo
                    })

                    if relativa.startswith("1. F17"):
                        cnt_f17 += 1
                    elif relativa.startswith("2. FORMATOS MP"):
                        cnt_mp += 1
                    elif relativa.startswith("3. MANTENIMIENTO"):
                        cnt_prev += 1
                    else:
                        cnt_rev += 1

                if len(lista_keys) == 1 and completadas < total_fotos:
                    time.sleep(3.5)

                renderizar_panel_futurista(
                    panel, total_fotos, total_otros, completadas, cnt_f17, cnt_mp, cnt_prev, cnt_rev,
                    f"Analizando: {nombre[:28]}..."
                )

    renderizar_panel_futurista(
        panel, total_fotos, total_otros, total_fotos, cnt_f17, cnt_mp, cnt_prev, cnt_rev, "✅ ¡Proceso Finalizado!"
    )

    if rellenar_vacias:
        rellenar_carpetas_vacias(carpeta_objetivo, todas_subcarpetas)

    return registros, total_otros


# --- INTERFAZ WEB ---
st.title("📡 Ordenador Automático de Inspección Telecom")
st.markdown("Clasifica fotografías en **F17** y **Mantenimiento Preventivo**, y agrupa **Videos, PDFs y Excel** automáticamente en **2. FORMATOS MP**.")

with st.container(border=True):
    st.subheader("🔑 Paso 1: Ingresa tus Gemini API Keys (Soporte Multi-Clave)")
    col_key, col_btn = st.columns([4, 1], vertical_alignment="bottom")
    with col_key:
        raw_keys_input = st.text_area(
            "Pega 1, 2, 3 o más API Keys (una debajo de otra). Si una agota sus tokens, salta sola a la siguiente:",
            value=os.getenv("GEMINI_API_KEY", ""),
            height=95,
            placeholder="AIzaSyClave1...\nAIzaSyClave2...\nAIzaSyClave3..."
        )
    with col_btn:
        verificar_click = st.button("Verificar Claves", use_container_width=True)

    lista_claves = parsear_api_keys(raw_keys_input)
    st.caption(f"Claves detectadas en lista: **{len(lista_claves)}** (el sistema rotará automáticamente entre ellas)")

    if verificar_click:
        if not lista_claves:
            st.warning("Pega al menos una API Key antes de verificar.")
        else:
            for i, k in enumerate(lista_claves, start=1):
                with st.spinner(f"Verificando Clave #{i}..."):
                    valida, msg = probar_api_key(k)
                    if valida:
                        st.success(f"Clave #{i} ({k[:8]}...): {msg}")
                    else:
                        st.error(f"Clave #{i} ({k[:8]}...): {msg}")

with st.sidebar:
    st.header("⚙️ Ajustes")
    hilos_paralelos = st.slider(
        "Velocidad (Fotos simultáneas)",
        min_value=1,
        max_value=8,
        value=4,
        help="Con 1 clave se ajusta solo a velocidad segura; con 2+ claves trabaja en paralelo."
    )
    rellenar_no_aplica = st.checkbox("Rellenar carpetas vacías con 'NO APLICA.jpg'", value=True)
    st.divider()
    st.caption(f"Entorno detectado: {'☁️ Nube (Streamlit)' if ES_NUBE else '💻 PC Local'}")
    st.caption(f"Soporte HEIC (iPhone): {'✅ Activo' if SOPORTE_HEIC else '⚠️ No instalado'}")

st.subheader("📂 Paso 2: Selecciona cómo deseas ordenar tus archivos")


def renderizar_modo_subida():
    st.markdown("Sube un archivo **.ZIP** con el nombre de tu estación (o fotos/videos/PDF/Excel sueltos) de hasta **10 GB**.")
    nombre_estacion_manual = st.text_input(
        "Nombre de la Estación / Site (Opcional si subes un .ZIP, se usará para el archivo descargado):",
        placeholder="Ej: 1. Palmeras Mantenimiento"
    )
    archivos_subidos = st.file_uploader(
        "Selecciona archivo ZIP o multimedia",
        accept_multiple_files=True,
        type=["zip", "jpg", "jpeg", "png", "webp", "bmp", "heic", "mp4", "mov", "avi", "mkv", "pdf", "xlsx", "xls", "csv", "docx"]
    )
    if st.button("🚀 Clasificar y Generar ZIP", type="primary"):
        if not lista_claves:
            st.error("Ingresa al menos una Gemini API Key en el Paso 1.")
        elif not archivos_subidos:
            st.warning("Sube al menos un archivo o ZIP primero.")
        else:
            nombre_base_salida = nombre_estacion_manual.strip()
            if not nombre_base_salida:
                zips_subidos = [f.name for f in archivos_subidos if f.name.lower().endswith(".zip")]
                if zips_subidos:
                    nombre_base_salida = os.path.splitext(zips_subidos[0])[0]
                else:
                    nombre_base_salida = "Inspeccion_Estacion"

            nombre_zip_final = f"{nombre_base_salida}_ORDENADO.zip"

            tmp_dir = tempfile.mkdtemp()
            tmp_zip_out = tempfile.NamedTemporaryFile(delete=False, suffix=".zip").name

            with st.spinner("Extrayendo archivos en servidor..."):
                for up in archivos_subidos:
                    if up.name.lower().endswith(".zip"):
                        extraer_zip_seguro(up, tmp_dir)
                    else:
                        ruta_guardado = os.path.join(tmp_dir, up.name)
                        with open(ruta_guardado, "wb") as f:
                            f.write(up.getbuffer())

            regs, n_mp_directos = procesar_carpeta(tmp_dir, lista_claves, hilos_paralelos, rellenar_no_aplica)

            with st.spinner("Empaquetando carpetas finales..."):
                with zipfile.ZipFile(tmp_zip_out, "w", zipfile.ZIP_STORED) as zf:
                    for raiz, dirs, files in os.walk(tmp_dir):
                        if raiz != tmp_dir:
                            rel_dir = os.path.relpath(raiz, tmp_dir).replace("\\", "/") + "/"
                            zf.writestr(rel_dir, "")
                        for file in files:
                            if file == "NO APLICA.jpg" and raiz == tmp_dir:
                                continue
                            full_path = os.path.join(raiz, file)
                            arcname = os.path.relpath(full_path, tmp_dir).replace("\\", "/")
                            zf.write(full_path, arcname)

            st.write(f"**Resumen:** {len(regs)} fotos analizadas | {n_mp_directos} archivos (videos/PDF/Excel) enviados directo a `2. FORMATOS MP`")
            if regs:
                st.dataframe(regs, use_container_width=True)

            with open(tmp_zip_out, "rb") as f_zip:
                st.download_button(
                    label=f"📥 Descargar {nombre_zip_final}",
                    data=f_zip,
                    file_name=nombre_zip_final,
                    mime="application/zip",
                    type="primary"
                )


def renderizar_modo_local():
    st.markdown("**Modo PC Local:** Ordena directo en tu disco duro sin subir archivos a internet.")
    if "ruta_carpeta_seleccionada" not in st.session_state:
        st.session_state["ruta_carpeta_seleccionada"] = ""

    col_ruta, col_examinar = st.columns([4, 1], vertical_alignment="bottom")
    with col_examinar:
        if st.button("📂 Examinar Carpeta...", use_container_width=True):
            elegida = seleccionar_carpeta_windows()
            if elegida:
                st.session_state["ruta_carpeta_seleccionada"] = elegida

    with col_ruta:
        ruta_local = st.text_input(
            "Ruta de la carpeta con fotos:",
            value=st.session_state["ruta_carpeta_seleccionada"],
            placeholder=r"C:\Users\frc\Desktop\PADRE ABAD"
        )
        st.session_state["ruta_carpeta_seleccionada"] = ruta_local

    if st.button("🚀 Ordenar Carpeta Local", type="primary"):
        if not lista_claves:
            st.error("Ingresa al menos una Gemini API Key en el Paso 1.")
        elif not ruta_local or not os.path.isdir(ruta_local):
            st.error("La ruta ingresada no existe o no es una carpeta válida.")
        else:
            regs, n_mp_directos = procesar_carpeta(ruta_local, lista_claves, hilos_paralelos, rellenar_no_aplica)
            st.write(f"**Resumen:** {len(regs)} fotos analizadas | {n_mp_directos} archivos (videos/PDF/Excel) enviados directo a `2. FORMATOS MP`")
            if regs:
                st.dataframe(regs, use_container_width=True)


if ES_NUBE:
    st.info("🌐 Estás usando la versión Web en la Nube. Comprime tu carpeta en **.ZIP** y súbela aquí abajo.")
    renderizar_modo_subida()
else:
    tab_local, tab_nube = st.tabs(["💻 Carpeta Local en PC (Con botón Examinar)", "☁️ Subir Archivos o ZIP"])
    with tab_local:
        renderizar_modo_local()
    with tab_nube:
        renderizar_modo_subida()

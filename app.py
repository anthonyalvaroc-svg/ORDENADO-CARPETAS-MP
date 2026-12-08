# -*- coding: utf-8 -*-
import os
import shutil
import base64
import time
import unicodedata
import requests
import io
import zipfile
import tempfile
import html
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

MODELOS_PERMITIDOS = [
    "gemini-3.5-flash",
    "gemini-3.8-flash",
    "gemini-2.5-flash"
]

CARPETAS_DESTINO = [
    "1. F17-CARPETA DE FOTOS",
    "2. FORMATOS MP",
    "3. MANTENIMIENTO PREVENTIVO",
    "0. PARA REVISAR"
]

ESTRUCTURA = {
    "3. MANTENIMIENTO PREVENTIVO": [
        "1. Personal con EPPs & Equipos utilizados | Foto en campo del personal tecnico con EPPs puestos, reunidos en charla de 5 minutos o mostrando equipos y herramientas (telurometro, pinza, desarmadores, brujula). NO hojas escaneadas ni PDF.",
        "2. Altura de torre | Foto de arriba hacia abajo o abajo hacia arriba de torre, altura torre base, roldana superior e inferior",
        "3. Medida de pedestal | Foto panoramica midiendo altura, largo y ancho de pedestal",
        "4. Limpieza de fanales | Fotos de limpieza de fanales y fotocelda",
        "5. Limpieza de pozos | Fotos de limpieza de pozos tierra, incluye pintado",
        "6. Limpieza del site y Polimero | Fotos de limpieza de pisos, paredes, escalerilla, bastidores, polimero o PVC en torre",
        "7. Trabajo en contador | Fotos panoramica, limpieza y medicion de contadores",
        "8. Aceitado en chapas y bisagras | Fotos de limpieza y aceitado de chapas y bisagras de puertas en site",
        "9. Validacion de diagrama unifilar de tableros | Foto de dibujo en hoja del diagrama actual desde suministro hacia tableros con llaves",
        "10. Prueba de espesor | Fotos de medidor de espesor de pintura y galvanizado en valor mils en torre",
        "11. Prueba de adherencia | Fotos de corte, cinta cerrada, cinta abierta en pintura de torre",
        "12. Limpieza y engrase de BT | Fotos antes, con espatula y despues engrasado de barras en piso y torre",
        "13. Mantenimiento de tableros | Fotos de limpieza con brocha y torque de tableros en estacion",
        "14. Medicion de tableros | Fotos de mediciones con pinza de amperios R S T y voltaje RS RT ST en IG y tableros",
        "15. Limpieza de pedestal | Fotos de limpieza con escoba en pedestal y base de vientos u arriostres",
        "16. Mantenimiento y medidas de equipos en piso | Fotos de limpieza con escoba y medicion con wincha de equipos en piso ancho largo altura",
        "17. Brujula | Fotos de brujula y escrito con plumon el azimut en pata de torre",
        "18. GPS | Fotos panoramica y de cerca a pantalla de GPS en base de torre mostrando coordenadas grados minutos segundos",
        "19. Altura de edificio | Fotos midiendo altura de edificio, parapeto y escalera azotea",
        "20. Uso de nivel | Foto panoramica de nivel de burbuja en montante de torre, mastil o monopolo",
        "21. Aplicacion de spray | Foto aplicando spray anticorrosivo en linea de vida, vientos, grampas y grilletes oxidados",
        "22. Soportes vacios en torre, mastil, altura y azimut | Fotos panoramica y medida de tubo vacio, azimut y altura eje de soportes vacios",
        "23. Vistas de las cordenadas de cada arista del site | Fotos de GPS en esquina de sala equipos con letras A B C D escritas con plumon",
        "24. Vistas de las medidas del perimetro del site | Fotos panoramica y cerca midiendo con wincha ancho, largo y altura de sala de equipo",
        "25. Mantenimiento de ramas y hojas del monopolo | Fotos de limpieza de ojos y cambio de cintillo de hojas en monopolo mimetizado",
        "26. Mantenimiento de aires forzados y video de funcionamiento | Fotos de limpieza, placas, medicion de inyector y extractor de aire, rejilla",
        "27. Altura soporte ocupados | Fotos panoramica de altura de eje de soportes ocupados con texto escrito de operador y equipo",
        "28. Vista de Azotea | Fotos panoramica de azotea de propietario por los 4 lados",
        "29. Vista de Limpieza exterior 4 lados | Fotos de limpieza exterior de basura y maleza antes y despues",
        "30. Fotos del mtto de video camara | Fotos de limpieza de camara de seguridad y torque tablero"
    ],
    "1. F17-CARPETA DE FOTOS": [
        "1. Caminos | Fotos de caminos, calles desde custodia hacia site, caminata hacia cerro",
        "2. Edificio & Cercos | Fotos panoramicas del edificio o cerco exterior del site por los 4 lados",
        "3. Medidor & Tableros & Contadores | Fotos panoramicas de tableros, suministros y contadores",
        "4. Accesos & Puertas | Fotos de acceso a edificio, puertas, escaleras, llaves o candados",
        "5. Base de torre & Linea de Vida | Fotos de pedestal de torre y base de vientos o arriostres por los 4 lados",
        "6. Equipos en piso & Losas | Fotos panoramicos de gabinetes, plataforma, modulos y GPS en piso",
        "7. Sistema de puesta a tierra | Fotos de barras en piso y torre, cable de bajada de aterramiento, pararrayo y pozos tierra",
        "8. Portacables & Escalerillas rack | Fotos de escalerilla portacables en piso y torre",
        "9. Sistema de balizamiento | Fotos de fanales, fotocelda, cable vulcanizado y prueba de luz",
        "10. Equipos en torre | Fotos panoramico de antenas o equipos en torre, etiqueta, cables, medicion de tubo",
        "11. Vista encima de torre | Fotos tomadas desde arriba de la torre hacia abajo por los 4 lados",
        "12. Vista panoramica de torre | Fotos panoramico completo de torre incluyendo zoom de roldana por los 4 lados",
        "13. Vista de site general | Fotos generales interiores de pisos, paredes, equipos, letrero, luminarias, tomacorrientes",
        "14. Transformadores & Postes | Fotos de postes de acometida y poste con transformador electrico",
        "15. Vistas de 30 encima de torre cada foto SMB | Fotos panoramicas horizontales de horizonte desde arriba de torre",
        "16. Generadores | Fotos de generadores electricos, tanque combustible y area de generador",
        "17. Estado de torre | Fotos de cerca de angulos, perneria, prueba de torque, pintura y corrosion en torre",
        "18. Vista panoramica de la estacion por dentro y fuera | Fotos panoramicas de paredes por dentro y fuera por 4 lados",
        "19. Vista de ingreso de Fibra Optica, identificar Operador, abrir cajas de pase | Fotos de etiquetas de operador de fibra optica, cajas de pase abiertas",
        "20. Diagrama Unifilar desde Medidor hasta tableros | Dibujo en hoja de diagrama de recorrido desde suministro ATP hacia tablero ATP",
        "21. Diagrama Unifilar de Tableros | Dibujo en hoja de diagrama de recorrido de suministro operador hacia tablero operador",
        "22. Diagrama de traslado desde Provincia al site | Foto de hoja escrita con ruta de traslado desde custodia hacia el site y tiempos",
        "23. Vista de concertina | Fotos de alambre concertina verificando corrosion o cortes antes y despues",
        "24. Vista de buzones abiertos y cerrados | Fotos de buzones de concreto en suelo abiertos y cerrados con fibra optica",
        "25. Etiquetado de llaves y video de validacion | Fotos de llaves sueltas etiquetadas en el piso",
        "26. Estado de polimero, pvc, persiana, radomo, etc | Fotos panoramica de paneles de polimero o PVC, perneria y empalmes",
        "27. Vista de luminarias en poste, site, arqueta | Fotos de luminarias apagadas y prendidas en sala equipos y poste",
        "28. Fotos de gestion ambiental | Fotos de charla ambiental en campo, senalizacion ambiental, tachos o gestion de residuos",
        "29. Fotos de cambio de bateria | Fotos de banco de baterias, medicion con multimetro y candado nuevo"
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
    claves = []
    for k in raw:
        limpia = k.strip().strip('"').strip("'")
        if limpia and limpia not in claves:
            claves.append(limpia)
    return claves


def probar_una_api_key(api_key):
    url_models = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key.strip()}"
    try:
        r = requests.get(url_models, timeout=15)
        if r.status_code in (401, 403):
            return False, f"Clave inválida o sin permisos (HTTP {r.status_code})"
        if r.status_code == 429:
            return False, "Cuota agotada (HTTP 429)"
        if r.status_code == 200:
            data = r.json()
            modelos_disp = [m.get("name", "").replace("models/", "") for m in data.get("models", [])]
            for mod in MODELOS_PERMITIDOS:
                if mod in modelos_disp:
                    return True, f"Activa y lista (Modelo {mod} disponible)"
            return True, "Activa y válida"
    except requests.exceptions.Timeout:
        return False, "Tiempo de espera agotado conectando con Google"
    except Exception as e:
        return False, f"Error de red: {str(e)[:80]}"

    return False, f"Error HTTP {r.status_code}"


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
        "Clasifica esta foto de inspeccion de telecomunicaciones en UNA sola ruta exacta de la lista:\n\n"
        f"{lista_texto}\n\n"
        "REGLA ESTRICTA: Responde en UNA SOLA LINEA unicamente con la ruta exacta "
        "(ejemplo: 3. MANTENIMIENTO PREVENTIVO/17. Brujula o 2. FORMATOS MP). "
        "No agregues explicaciones ni listas. Si no encaja en ninguna, responde: REVISAR"
    )


def preparar_imagen_base64(ruta_imagen):
    if ruta_imagen.lower().endswith(".heic") and not SOPORTE_HEIC:
        raise RuntimeError("Falta pillow-heif")
    with Image.open(ruta_imagen) as img:
        img = img.convert("RGB")
        img.thumbnail((512, 512))
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=70)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")


def clasificar_con_rotacion_keys(ruta_imagen, prompt, lista_keys, indice_inicial=0):
    try:
        b64_data = preparar_imagen_base64(ruta_imagen)
    except Exception:
        return ruta_imagen, "REVISAR", "Error de lectura"

    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": "image/jpeg", "data": b64_data}}
            ]
        }],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1024}
    }

    url_base = "https://generativelanguage.googleapis.com/v1beta/models"
    total_keys = len(lista_keys)
    keys_invalidas = 0

    for offset in range(total_keys):
        idx_actual = (indice_inicial + offset) % total_keys
        api_key = lista_keys[idx_actual]
        etiqueta_key = f"Key #{idx_actual + 1}"

        for modelo in MODELOS_PERMITIDOS:
            url = f"{url_base}/{modelo}:generateContent?key={api_key.strip()}"
            try:
                resp = requests.post(url, json=payload, timeout=45)
                if resp.status_code != 200:
                    if resp.status_code in (401, 403):
                        keys_invalidas += 1
                        break
                    elif resp.status_code == 400:
                        return ruta_imagen, "REVISAR", "Imagen no procesable"
                    elif resp.status_code == 429:
                        break
                    time.sleep(1)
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

                lineas = [l.strip() for l in texto_final.splitlines() if l.strip()]
                resultado = lineas[0].strip('"').strip("'") if lineas else ""
                if resultado:
                    return ruta_imagen, resultado, f"{modelo} ({etiqueta_key})"
                break
            except Exception:
                time.sleep(1)

    if keys_invalidas == total_keys:
        return ruta_imagen, "ERROR_KEY", "Todas las API Keys ingresadas son inválidas o fueron bloqueadas."

    return ruta_imagen, "SATURADO", "Cuota agotada en todas las claves"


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


def cargar_fuente_grande(tamano=185):
    rutas_fuentes = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf",
        "arialbd.ttf",
        "arial.ttf"
    ]
    for ruta in rutas_fuentes:
        try:
            return ImageFont.truetype(ruta, tamano)
        except Exception:
            continue
    try:
        return ImageFont.load_default(size=tamano)
    except TypeError:
        return ImageFont.load_default()


def rellenar_carpetas_vacias(carpeta_base, todas_subcarpetas):
    ruta_plantilla = os.path.join(carpeta_base, "NO APLICA.jpg")
    ancho, alto = 1000, 700
    img = Image.new("RGB", (ancho, alto), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Marco rojo grueso alrededor de la tarjeta
    draw.rectangle([25, 25, ancho - 25, alto - 25], outline=(220, 30, 30), width=14)

    font = cargar_fuente_grande(185)

    # Centrar "NO" y "APLICA" con precision
    bbox_no = draw.textbbox((0, 0), "NO", font=font)
    w_no = bbox_no[2] - bbox_no[0]
    h_no = bbox_no[3] - bbox_no[1]

    bbox_ap = draw.textbbox((0, 0), "APLICA", font=font)
    w_ap = bbox_ap[2] - bbox_ap[0]
    h_ap = bbox_ap[3] - bbox_ap[1]

    espacio_vertical = 45
    alto_total = h_no + espacio_vertical + h_ap
    y_inicio = (alto - alto_total) // 2 - 15

    draw.text(((ancho - w_no) // 2, y_inicio), "NO", fill=(220, 30, 30), font=font)
    draw.text(((ancho - w_ap) // 2, y_inicio + h_no + espacio_vertical), "APLICA", fill=(220, 30, 30), font=font)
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


def render_panel_futurista(contenedor, stats):
    total_lote = max(stats["total_lote"], 1)
    procesados = stats["procesados"]
    pendientes = max(stats["total_lote"] - procesados, 0)
    pct = int((procesados / total_lote) * 100)
    activo = stats["en_proceso"]

    pulse_cls = "pulse-core" if activo else ""
    glow_f17 = "card-active" if stats["f17"] > 0 else ""
    glow_mp = "card-active" if stats["mp"] > 0 else ""
    glow_prev = "card-active" if stats["preventivo"] > 0 else ""
    glow_rev = "card-active" if stats["revisar"] > 0 else ""
    archivo_actual = html.escape(stats.get("ultimo_archivo", "En espera..."))

    html_panel = f"""
    <style>
    @keyframes pulseGlow {{
        0% {{ box-shadow: 0 0 12px rgba(0, 240, 255, 0.35), inset 0 0 8px rgba(0, 240, 255, 0.2); }}
        50% {{ box-shadow: 0 0 28px rgba(0, 240, 255, 0.85), inset 0 0 16px rgba(0, 240, 255, 0.5); }}
        100% {{ box-shadow: 0 0 12px rgba(0, 240, 255, 0.35), inset 0 0 8px rgba(0, 240, 255, 0.2); }}
    }}
    .cyber-board {{
        background: radial-gradient(circle at 50% 45%, #112229 0%, #0a1014 85%);
        border: 1px solid #1e3a44;
        border-radius: 16px;
        padding: 24px 20px;
        color: #e2f1f8;
        font-family: 'Segoe UI', Roboto, sans-serif;
        margin: 12px 0 18px 0;
        box-shadow: 0 10px 30px rgba(0,0,0,0.55);
    }}
    .cyber-grid {{
        display: grid;
        grid-template-columns: 1fr 180px 1.25fr;
        align-items: center;
        gap: 16px;
    }}
    .node-card {{
        background: rgba(16, 28, 34, 0.85);
        border: 1px solid #243b44;
        border-radius: 12px;
        padding: 12px 16px;
        margin-bottom: 10px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        transition: all 0.25s ease;
    }}
    .node-card:last-child {{ margin-bottom: 0; }}
    .card-active {{
        border-color: #00e676;
        background: linear-gradient(90deg, rgba(0, 230, 118, 0.12) 0%, rgba(16, 28, 34, 0.9) 100%);
        box-shadow: 0 0 15px rgba(0, 230, 118, 0.2);
    }}
    .dot-cyan {{ height: 9px; width: 9px; background: #00f0ff; border-radius: 50%; display: inline-block; margin-right: 8px; box-shadow: 0 0 8px #00f0ff; }}
    .dot-green {{ height: 9px; width: 9px; background: #00e676; border-radius: 50%; display: inline-block; margin-right: 8px; box-shadow: 0 0 8px #00e676; }}
    .dot-amber {{ height: 9px; width: 9px; background: #ffab00; border-radius: 50%; display: inline-block; margin-right: 8px; box-shadow: 0 0 8px #ffab00; }}
    .node-title {{ font-weight: 600; font-size: 0.92rem; color: #f0f8ff; }}
    .node-sub {{ font-size: 0.75rem; color: #7f9ba6; margin-top: 2px; }}
    .node-badge {{
        font-size: 1.05rem;
        font-weight: 700;
        color: #00f0ff;
        background: rgba(0, 240, 255, 0.1);
        padding: 3px 10px;
        border-radius: 8px;
        border: 1px solid rgba(0, 240, 255, 0.25);
    }}
    .card-active .node-badge {{
        color: #00e676;
        background: rgba(0, 230, 118, 0.15);
        border-color: rgba(0, 230, 118, 0.4);
    }}
    .core-box {{
        background: linear-gradient(145deg, #0f252e, #09151a);
        border: 2px solid #00f0ff;
        border-radius: 16px;
        padding: 18px 10px;
        text-align: center;
        position: relative;
    }}
    .pulse-core {{ animation: pulseGlow 1.6s infinite; }}
    .core-label {{ font-size: 0.72rem; letter-spacing: 1.5px; text-transform: uppercase; color: #00f0ff; font-weight: 700; }}
    .core-pct {{ font-size: 1.75rem; font-weight: 800; color: #ffffff; margin: 4px 0; text-shadow: 0 0 10px rgba(0,240,255,0.6); }}
    .core-status {{ font-size: 0.72rem; color: #8ab4c4; }}
    .metrics-bar {{
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        text-align: center;
        margin-top: 20px;
        padding-top: 16px;
        border-top: 1px solid #1b313a;
    }}
    .m-label {{ font-size: 0.78rem; color: #7f9ba6; }}
    .m-val {{ font-size: 1.35rem; font-weight: 700; color: #ffffff; margin-top: 2px; }}
    .progress-wrap {{ margin-top: 14px; }}
    .progress-head {{ display: flex; justify-content: space-between; font-size: 0.8rem; color: #9bb7c4; margin-bottom: 6px; }}
    .progress-track {{ width: 100%; height: 9px; background: #142229; border-radius: 99px; overflow: hidden; border: 1px solid #223842; }}
    .progress-fill {{
        height: 100%;
        width: {pct}%;
        background: linear-gradient(90deg, #00b0ff 0%, #00e676 100%);
        box-shadow: 0 0 12px rgba(0, 230, 118, 0.7);
        transition: width 0.3s ease;
    }}
    </style>

    <div class="cyber-board">
        <div class="cyber-grid">
            <div>
                <div class="node-card">
                    <div>
                        <div class="node-title"><span class="dot-cyan"></span>Fotos de sitio</div>
                        <div class="node-sub">{stats['in_fotos']} arch. detectados</div>
                    </div>
                    <div class="node-badge">{stats['in_fotos']}</div>
                </div>
                <div class="node-card">
                    <div>
                        <div class="node-title"><span class="dot-cyan"></span>Videos, PDF y Excel</div>
                        <div class="node-sub">{stats['in_directos']} arch. directos a MP</div>
                    </div>
                    <div class="node-badge">{stats['in_directos']}</div>
                </div>
            </div>

            <div class="core-box {pulse_cls}">
                <div class="core-label">IA Clasificador</div>
                <div class="core-pct">{pct} %</div>
                <div class="core-status">{'⚡ Procesando...' if activo else '✅ Completado'}</div>
            </div>

            <div>
                <div class="node-card {glow_f17}">
                    <div>
                        <div class="node-title"><span class="dot-green"></span>1. F17-Carpeta de Fotos</div>
                        <div class="node-sub">Actas F17, torres, equipos y vistas</div>
                    </div>
                    <div class="node-badge">{stats['f17']}</div>
                </div>
                <div class="node-card {glow_mp}">
                    <div>
                        <div class="node-title"><span class="dot-green"></span>2. Formatos MP</div>
                        <div class="node-sub">Videos, PDFs, Excel y formatos firmados</div>
                    </div>
                    <div class="node-badge">{stats['mp']}</div>
                </div>
                <div class="node-card {glow_prev}">
                    <div>
                        <div class="node-title"><span class="dot-green"></span>3. Mantenimiento Preventivo</div>
                        <div class="node-sub">EPPs, mediciones, limpieza y torque</div>
                    </div>
                    <div class="node-badge">{stats['preventivo']}</div>
                </div>
                <div class="node-card {glow_rev}">
                    <div>
                        <div class="node-title"><span class="dot-amber"></span>0. Para Revisar</div>
                        <div class="node-sub">Archivos sin coincidencia exacta</div>
                    </div>
                    <div class="node-badge">{stats['revisar']}</div>
                </div>
            </div>
        </div>

        <div class="metrics-bar">
            <div>
                <div class="m-label">Clasificados</div>
                <div class="m-val">{procesados}</div>
            </div>
            <div>
                <div class="m-label">Pendientes</div>
                <div class="m-val">{pendientes}</div>
            </div>
            <div>
                <div class="m-label">Avance lote</div>
                <div class="m-val">{pct} %</div>
            </div>
        </div>

        <div class="progress-wrap">
            <div class="progress-head">
                <span>Progreso de organización del sitio · <strong style="color:#00f0ff;">{archivo_actual}</strong></span>
                <span>{procesados} de {stats['total_lote']} archivos</span>
            </div>
            <div class="progress-track">
                <div class="progress-fill"></div>
            </div>
        </div>
    </div>
    """
    contenedor.markdown(html_panel, unsafe_allow_html=True)


def procesar_carpeta(carpeta_objetivo, lista_keys, hilos=4, rellenar_vacias=True):
    mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, todas_subcarpetas = crear_estructura_carpetas(carpeta_objetivo)
    fotos, archivos_directos_mp = [], []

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
                archivos_directos_mp.append(ruta_completa)

    registros = []
    carpeta_mp = os.path.join(carpeta_objetivo, "2. FORMATOS MP")
    for item_mp in archivos_directos_mp:
        nombre_mp = os.path.basename(item_mp)
        mover_sin_sobrescribir(item_mp, carpeta_mp)
        registros.append({"Archivo": nombre_mp, "Destino": "2. FORMATOS MP", "Motor": "Regla directa (Video/PDF/Excel)"})

    total_fotos = len(fotos)
    total_lote = total_fotos + len(archivos_directos_mp)

    stats = {
        "in_fotos": total_fotos,
        "in_directos": len(archivos_directos_mp),
        "total_lote": total_lote,
        "procesados": len(archivos_directos_mp),
        "f17": 0,
        "mp": len(archivos_directos_mp),
        "preventivo": 0,
        "revisar": 0,
        "en_proceso": total_fotos > 0,
        "ultimo_archivo": "Iniciando análisis con IA..." if total_fotos > 0 else "Archivos directos ordenados"
    }

    panel_futurista = st.empty()
    render_panel_futurista(panel_futurista, stats)

    prompt = construir_prompt()
    carpeta_revisar = os.path.join(carpeta_objetivo, "0. PARA REVISAR")

    if total_fotos > 0:
        with ThreadPoolExecutor(max_workers=hilos) as executor:
            futuros = {
                executor.submit(clasificar_con_rotacion_keys, f, prompt, lista_keys, i): f
                for i, f in enumerate(fotos)
            }
            for futuro in as_completed(futuros):
                ruta_foto, ruta_ia, info = futuro.result()
                nombre = os.path.basename(ruta_foto)
                stats["procesados"] += 1
                stats["ultimo_archivo"] = nombre

                if ruta_ia == "ERROR_KEY":
                    st.error(info)
                    executor.shutdown(wait=False, cancel_futures=True)
                    break

                if ruta_ia == "SATURADO":
                    stats["revisar"] += 1
                    registros.append({"Archivo": nombre, "Destino": "Pendiente (Cuota agotada)", "Motor": info})
                else:
                    carpeta_final = buscar_carpeta_destino(
                        ruta_ia, mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, carpeta_revisar
                    )
                    mover_sin_sobrescribir(ruta_foto, carpeta_final)
                    relativa = os.path.relpath(carpeta_final, carpeta_objetivo)
                    registros.append({"Archivo": nombre, "Destino": relativa, "Motor": info})

                    if relativa.startswith("1. F17"):
                        stats["f17"] += 1
                    elif relativa.startswith("2. FORMATOS MP"):
                        stats["mp"] += 1
                    elif relativa.startswith("3. MANTENIMIENTO"):
                        stats["preventivo"] += 1
                    else:
                        stats["revisar"] += 1

                if stats["procesados"] % 2 == 0 or stats["procesados"] == total_lote:
                    render_panel_futurista(panel_futurista, stats)

    stats["en_proceso"] = False
    stats["ultimo_archivo"] = "Lote finalizado"
    render_panel_futurista(panel_futurista, stats)

    if rellenar_vacias:
        rellenar_carpetas_vacias(carpeta_objetivo, todas_subcarpetas)

    return registros, len(archivos_directos_mp)


# --- INTERFAZ WEB ---
st.title("📡 Ordenador Automático de Inspección Telecom")
st.markdown("Clasifica fotografías, videos, PDFs y archivos Excel de mantenimiento preventivo e inspecciones F17.")

with st.container(border=True):
    st.subheader("🔑 1. Ingresa tus API Keys de Google Gemini (Rotación Automática)")
    st.caption("Puedes pegar 1, 2, 3 o más claves (una por línea o separadas por coma). Si una agota sus tokens/cuota, saltará automáticamente a la siguiente.")
    col_key, col_btn = st.columns([4, 1], vertical_alignment="bottom")
    with col_key:
        api_keys_raw = st.text_area(
            "Claves API",
            value=os.getenv("GEMINI_API_KEY", ""),
            placeholder="AIzaSyClave1...\nAIzaSyClave2...\nAIzaSyClave3...",
            height=95,
            label_visibility="collapsed"
        )
    with col_btn:
        verificar_btn = st.button("Verificar Claves", use_container_width=True)

    lista_claves = parsear_api_keys(api_keys_raw)

    if verificar_btn:
        if not lista_claves:
            st.warning("Pega al menos una API Key en el recuadro.")
        else:
            for idx_k, k_val in enumerate(lista_claves, start=1):
                with st.spinner(f"Probando Clave #{idx_k}..."):
                    ok, msg = probar_una_api_key(k_val)
                    if ok:
                        st.success(f"Clave #{idx_k}: {msg}")
                    else:
                        st.error(f"Clave #{idx_k}: {msg}")

with st.sidebar:
    st.header("⚙️ Ajustes de Rendimiento")
    if lista_claves:
        st.info(f"🔑 **{len(lista_claves)}** API Key(s) listas para rotar.")
    hilos_paralelos = st.slider(
        "Velocidad (Fotos simultáneas)",
        min_value=1,
        max_value=8,
        value=4,
        help="Para 1,000 - 2,000 fotos se recomienda 4 a 6 hilos."
    )
    rellenar_no_aplica = st.checkbox("Rellenar carpetas vacías con 'NO APLICA.jpg'", value=True)
    st.divider()
    st.caption(f"Soporte HEIC (iPhone): {'✅ Activo' if SOPORTE_HEIC else '⚠️ No instalado'}")

st.subheader("📁 2. Selecciona el método de carga")
tab_nube, tab_local = st.tabs(["☁️ Subir Archivos o ZIP (Navegador)", "💻 Ordenar Carpeta Local (Solo PC)"])

with tab_nube:
    st.markdown("Sube tus fotos, videos, PDFs, Excel o paquetes **.ZIP** (hasta 10 GB en local) y descarga todo ordenado.")
    archivos_subidos = st.file_uploader(
        "Selecciona archivos o paquetes ZIP",
        accept_multiple_files=True,
        type=["zip", "jpg", "jpeg", "png", "webp", "bmp", "heic", "mp4", "mov", "avi", "mkv", "pdf", "xlsx", "xls", "csv", "docx"]
    )
    if st.button("🚀 Clasificar y Generar ZIP", type="primary"):
        if not lista_claves:
            st.error("Primero pega al menos una Gemini API Key en el paso 1.")
        elif not archivos_subidos:
            st.warning("Sube al menos un archivo o ZIP primero.")
        else:
            tmp_dir = tempfile.mkdtemp()
            tmp_zip_out = tempfile.NamedTemporaryFile(delete=False, suffix=".zip").name

            with st.spinner("Extrayendo archivos en disco temporal..."):
                for up in archivos_subidos:
                    if up.name.lower().endswith(".zip"):
                        extraer_zip_seguro(up, tmp_dir)
                    else:
                        ruta_guardado = os.path.join(tmp_dir, up.name)
                        with open(ruta_guardado, "wb") as f:
                            f.write(up.getbuffer())

            regs, n_directos = procesar_carpeta(tmp_dir, lista_claves, hilos_paralelos, rellenar_no_aplica)

            with st.spinner("Empaquetando todas las carpetas en ZIP..."):
                with zipfile.ZipFile(tmp_zip_out, "w", zipfile.ZIP_STORED) as zf:
                    for raiz, dirs, files in os.walk(tmp_dir):
                        for d in dirs:
                            dir_full = os.path.join(raiz, d)
                            arc_dir = os.path.relpath(dir_full, tmp_dir).replace("\\", "/") + "/"
                            zf.writestr(arc_dir, "")
                        for file in files:
                            if file == "NO APLICA.jpg" and raiz == tmp_dir:
                                continue
                            full_path = os.path.join(raiz, file)
                            arcname = os.path.relpath(full_path, tmp_dir).replace("\\", "/")
                            zf.write(full_path, arcname)

            st.success(f"¡Proceso finalizado! {len(regs)} archivos organizados ({n_directos} enviados directo a 2. FORMATOS MP).")
            if regs:
                st.dataframe(regs, use_container_width=True)

            with open(tmp_zip_out, "rb") as f_zip:
                st.download_button(
                    label="📥 Descargar Inspección Ordenada (.ZIP)",
                    data=f_zip,
                    file_name="Inspeccion_Ordenada.zip",
                    mime="application/zip",
                    type="primary"
                )

with tab_local:
    st.markdown("**Solo funciona si ejecutas la app en tu propia PC:** Ordena directo en tu disco duro sin subir archivos.")
    ruta_local = st.text_input("Ruta de la carpeta con fotos:", placeholder=r"C:\Inspecciones\Site_Lima_01")
    if st.button("🚀 Ordenar Carpeta Local", type="primary"):
        if not lista_claves:
            st.error("Primero pega al menos una Gemini API Key en el paso 1.")
        elif not ruta_local or not os.path.isdir(ruta_local):
            st.error("La ruta ingresada no existe o no es una carpeta válida (si estás en Streamlit Cloud, usa la pestaña 'Subir Archivos o ZIP').")
        else:
            regs, n_directos = procesar_carpeta(ruta_local, lista_claves, hilos_paralelos, rellenar_no_aplica)
            st.success(f"¡Carpeta local ordenada! {len(regs)} archivos procesados ({n_directos} directos a 2. FORMATOS MP).")
            if regs:
                st.dataframe(regs, use_container_width=True)

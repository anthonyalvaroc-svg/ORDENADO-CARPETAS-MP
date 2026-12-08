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
    ".doc", ".docx"
)


def normalizar_texto(texto):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return " ".join(texto.lower().strip().split())


def parsear_api_keys(texto_keys):
    if not texto_keys:
        return []
    lineas = texto_keys.replace(",", "\n").splitlines()
    claves = []
    for l in lineas:
        c = l.strip()
        if c and c not in claves:
            claves.append(c)
    return claves


def crear_estructura_carpetas(carpeta_base):
    mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples = {}, {}, {}
    todas_subcarpetas = []

    os.makedirs(os.path.join(carpeta_base, "0. PARA REVISAR"), exist_ok=True)
    os.makedirs(os.path.join(carpeta_base, "2. FORMATOS MP"), exist_ok=True)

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
        "Eres un ingeniero experto en auditoria e inspeccion de estaciones base de telecomunicaciones (torres, monopolo, azoteas, energia, puesta a tierra, fibra optica).\n"
        "Analiza la fotografia y clasificala en UNA sola ruta exacta de la siguiente lista:\n\n"
        f"{lista_texto}\n\n"
        "REGLAS CRITICAS DE DESEMPATE PARA MAXIMA PRECISION:\n"
        "1. INTERVENCION vs INSPECCION PASIVA: Si en la foto aparecen manos, tecnicos trabajando o herramientas activas (escoba, brocha, spray anticorrosivo, espatula, pinza amperimetrica, telurometro, nivel de burbuja, brujula, wincha midiendo, medidor de espesor, cinta de adherencia) o texto escrito con plumon (azimut, letras A/B/C/D) -> clasifica OBLIGATORIAMENTE en '3. MANTENIMIENTO PREVENTIVO/...'.\n"
        "2. Si es una vista general, panoramica, estructural, etiqueta de fabrica o estado actual SIN manos ni herramientas ejecutando limpieza o medicion -> clasifica en '1. F17-CARPETA DE FOTOS/...'.\n"
        "3. FORMATOS vs DIAGRAMAS: Hojas impresas firmadas (PETAR, ATS, SCTR, Check List, asistencia) -> '2. FORMATOS MP'. Dibujos a mano alzada de circuitos o rutas -> van a las carpetas de Diagrama Unifilar o Diagrama de traslado dentro de F17 o MP.\n"
        "4. Responde SIEMPRE en formato JSON valido con exactamente dos claves: 'analisis' (1 frase corta de lo que ves) y 'ruta' (la ruta exacta de la lista, o 'REVISAR' solo si es totalmente ilegible)."
    )


def preparar_imagen_base64(ruta_imagen, max_size=768):
    if ruta_imagen.lower().endswith(".heic") and not SOPORTE_HEIC:
        raise RuntimeError("Falta pillow-heif")
    with Image.open(ruta_imagen) as img:
        img = img.convert("RGB")
        img.thumbnail((max_size, max_size))
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=82)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")


def extraer_ruta_desde_respuesta(texto_raw):
    limpio = texto_raw.strip()
    if limpio.startswith("```"):
        limpio = limpio.strip("`")
        if limpio.lower().startswith("json"):
            limpio = limpio[4:].strip()
    try:
        obj = json.loads(limpio)
        ruta = str(obj.get("ruta", "")).strip()
        analisis = str(obj.get("analisis", "")).strip()
        if ruta:
            return ruta, analisis
    except Exception:
        pass

    lineas = [l.strip() for l in limpio.splitlines() if l.strip()]
    return (lineas[0].strip('"').strip("'") if lineas else ""), ""


def clasificar_con_rotacion(ruta_imagen, prompt, api_keys, indice_inicio=0):
    try:
        b64_data = preparar_imagen_base64(ruta_imagen, max_size=768)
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

    url_base = "https://generativelanguage.googleapis.com/v1beta/models"
    total_keys = len(api_keys)
    ultimo_error = "Sin respuesta"

    for offset in range(total_keys):
        key_idx = (indice_inicio + offset) % total_keys
        api_key = api_keys[key_idx]
        etiqueta_key = f"Key #{key_idx + 1}"

        for modelo in MODELOS_PERMITIDOS:
            url = f"{url_base}/{modelo}:generateContent?key={api_key}"
            try:
                resp = requests.post(url, json=payload, timeout=45)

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

                    ruta_ia, analisis = extraer_ruta_desde_respuesta(texto_final)
                    if ruta_ia:
                        return ruta_imagen, ruta_ia, f"{modelo} ({etiqueta_key})", analisis
                    break

                elif resp.status_code in (401, 403):
                    ultimo_error = f"{etiqueta_key} inválida/sin permiso ({resp.status_code})"
                    break
                elif resp.status_code == 429:
                    ultimo_error = f"{etiqueta_key} sin cuota (429) -> saltando"
                    break
                elif resp.status_code == 400:
                    # Fallback sin JSON mode por si el modelo no lo soporta
                    payload_simple = dict(payload)
                    payload_simple["generationConfig"] = {"temperature": 0.1, "maxOutputTokens": 512}
                    resp2 = requests.post(url, json=payload_simple, timeout=45)
                    if resp2.status_code == 200:
                        data = resp2.json()
                        partes = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                        txt = partes[-1].get("text", "").strip() if partes else ""
                        ruta_ia, analisis = extraer_ruta_desde_respuesta(txt)
                        if ruta_ia:
                            return ruta_imagen, ruta_ia, f"{modelo} ({etiqueta_key})", analisis
                    ultimo_error = "Error 400 en imagen"
                    break
                else:
                    ultimo_error = f"HTTP {resp.status_code} en {modelo}"
                    time.sleep(1)

            except Exception as e:
                ultimo_error = f"Timeout/Red ({str(e)[:40]})"
                time.sleep(1)

    if "inválida" in ultimo_error and total_keys == 1:
        return ruta_imagen, "ERROR_FATAL", ultimo_error, "-"

    return ruta_imagen, "SATURADO", ultimo_error, "-"


def probar_api_keys(api_keys):
    resultados = []
    for idx, key in enumerate(api_keys, start=1):
        try:
            url_check = f"https://generativelanguage.googleapis.com/v1beta/models?key={key}"
            r_check = requests.get(url_check, timeout=15)
            if r_check.status_code != 200:
                resultados.append((f"Key #{idx} (...{key[-4:]})", False, f"Clave rechazada (HTTP {r_check.status_code})"))
                continue
        except Exception as e:
            resultados.append((f"Key #{idx} (...{key[-4:]})", False, f"Sin conexión: {str(e)[:50]}"))
            continue

        modelo_ok = None
        ultimo_msg = ""
        for modelo in MODELOS_PERMITIDOS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={key}"
            payload = {"contents": [{"parts": [{"text": "Responde OK"}]}]}
            try:
                r = requests.post(url, json=payload, timeout=30)
                if r.status_code == 200:
                    modelo_ok = modelo
                    break
                elif r.status_code == 429:
                    ultimo_msg = f"Cuota agotada en {modelo} (429)"
                else:
                    ultimo_msg = f"HTTP {r.status_code} en {modelo}"
            except Exception as e:
                ultimo_msg = f"Tiempo agotado en {modelo}: {str(e)[:40]}"

        if modelo_ok:
            resultados.append((f"Key #{idx} (...{key[-4:]})", True, f"Activa y lista ({modelo_ok})"))
        else:
            resultados.append((f"Key #{idx} (...{key[-4:]})", False, ultimo_msg))
    return resultados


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


def generar_imagen_no_aplica(ruta_salida):
    ancho, alto = 1200, 800
    img = Image.new("RGB", (ancho, alto), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    draw.rectangle([25, 25, ancho - 25, alto - 25], outline=(220, 25, 25), width=14)

    fuentes_candidatas = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "arialbd.ttf"
    ]
    font = None
    for ruta_f in fuentes_candidatas:
        if os.path.exists(ruta_f):
            try:
                font = ImageFont.truetype(ruta_f, 185)
                break
            except Exception:
                pass
    if font is None:
        try:
            font = ImageFont.load_default(size=160)
        except Exception:
            font = ImageFont.load_default()

    for idx_linea, palabra in enumerate(["NO", "APLICA"]):
        bbox = draw.textbbox((0, 0), palabra, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        x = (ancho - tw) // 2
        y = 175 + idx_linea * 240 if th > 50 else 220 + idx_linea * 200
        draw.text((x, y), palabra, fill=(220, 25, 25), font=font)

    img.save(ruta_salida, format="JPEG", quality=92)


def rellenar_carpetas_vacias(carpeta_base, todas_subcarpetas):
    ruta_plantilla = os.path.join(carpeta_base, "NO APLICA.jpg")
    generar_imagen_no_aplica(ruta_plantilla)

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


def render_monitor_futurista(contenedor, stats, total_fotos, total_directos):
    f17 = stats["f17"]
    mp = stats["mp"]
    prev = stats["prev"]
    rev = stats["rev"]
    procesadas = stats["procesadas"]
    pendientes = max(0, total_fotos - procesadas)
    pct = int((procesadas / total_fotos) * 100) if total_fotos > 0 else 100

    c_f17 = "#00f2fe" if f17 > 0 else "#475569"
    c_mp = "#38ef7d" if mp > 0 else "#475569"
    c_prev = "#a855f7" if prev > 0 else "#475569"
    c_rev = "#f59e0b" if rev > 0 else "#475569"

    # IMPORTANTE: Cero espacios a la izquierda para que Markdown de Streamlit no lo convierta en bloque <pre><code>
    html = (
        '<div style="background:linear-gradient(135deg,#070b14 0%,#0f172a 100%);border:1px solid #1e293b;border-radius:16px;padding:22px;margin:12px 0;font-family:sans-serif;color:#f8fafc;box-shadow:0 10px 30px rgba(0,242,254,0.08);">'
        '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;border-bottom:1px solid #1e293b;padding-bottom:10px;">'
        '<span style="font-size:13px;letter-spacing:1.5px;text-transform:uppercase;color:#38bdf8;font-weight:700;">⚡ NÚCLEO DE CLASIFICACIÓN NEURONAL TELECOM</span>'
        f'<span style="font-size:12px;color:#94a3b8;background:#020617;padding:4px 10px;border-radius:20px;border:1px solid #1e293b;">EN VIVO • {pct}%</span>'
        '</div>'
        '<div style="display:grid;grid-template-columns:1.1fr 0.9fr 1.3fr;gap:16px;align-items:center;">'
        '<div style="display:flex;flex-direction:column;gap:10px;">'
        '<div style="background:#0b1221;border:1px solid #1e293b;border-left:4px solid #38bdf8;border-radius:10px;padding:12px;display:flex;justify-content:space-between;align-items:center;">'
        f'<div><div style="font-size:13px;font-weight:700;color:#e2e8f0;">📷 Fotos de sitio (IA)</div><div style="font-size:11px;color:#64748b;">{total_fotos} fotos a clasificar</div></div>'
        f'<span style="background:#0284c7;color:#fff;font-weight:700;padding:4px 10px;border-radius:8px;font-size:13px;">{total_fotos}</span>'
        '</div>'
        '<div style="background:#0b1221;border:1px solid #1e293b;border-left:4px solid #10b981;border-radius:10px;padding:12px;display:flex;justify-content:space-between;align-items:center;">'
        f'<div><div style="font-size:13px;font-weight:700;color:#e2e8f0;">🎬 Videos, PDF y Excel</div><div style="font-size:11px;color:#64748b;">{total_directos} arch. directos a MP</div></div>'
        f'<span style="background:#059669;color:#fff;font-weight:700;padding:4px 10px;border-radius:8px;font-size:13px;">{total_directos}</span>'
        '</div>'
        '</div>'
        '<div style="display:flex;flex-direction:column;align-items:center;justify-content:center;padding:10px;">'
        '<div style="width:118px;height:118px;border-radius:50%;background:radial-gradient(circle,#0f172a 55%,#0284c7 100%);border:3px solid #38bdf8;box-shadow:0 0 25px rgba(56,189,248,0.45);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;">'
        '<div style="font-size:10px;letter-spacing:1px;color:#7dd3fc;text-transform:uppercase;">Clasificador</div>'
        f'<div style="font-size:26px;font-weight:800;color:#ffffff;line-height:1.1;">{pct}%</div>'
        '<div style="font-size:10px;color:#38ef7d;">GEMINI IA</div>'
        '</div>'
        '</div>'
        '<div style="display:flex;flex-direction:column;gap:8px;">'
        f'<div style="background:#0b1221;border:1px solid {c_f17};border-radius:10px;padding:9px 12px;display:flex;justify-content:space-between;align-items:center;">'
        '<div><div style="font-size:12px;font-weight:700;color:#f1f5f9;">1. F17-CARPETA DE FOTOS</div><div style="font-size:10px;color:#94a3b8;">29 subcarpetas técnicas</div></div>'
        f'<span style="font-size:15px;font-weight:800;color:#00f2fe;">{f17}</span>'
        '</div>'
        f'<div style="background:#0b1221;border:1px solid {c_mp};border-radius:10px;padding:9px 12px;display:flex;justify-content:space-between;align-items:center;">'
        '<div><div style="font-size:12px;font-weight:700;color:#f1f5f9;">2. FORMATOS MP</div><div style="font-size:10px;color:#94a3b8;">Videos, PDF, Excel y formatos</div></div>'
        f'<span style="font-size:15px;font-weight:800;color:#38ef7d;">{mp}</span>'
        '</div>'
        f'<div style="background:#0b1221;border:1px solid {c_prev};border-radius:10px;padding:9px 12px;display:flex;justify-content:space-between;align-items:center;">'
        '<div><div style="font-size:12px;font-weight:700;color:#f1f5f9;">3. MANTENIMIENTO PREVENTIVO</div><div style="font-size:10px;color:#94a3b8;">30 actividades de campo</div></div>'
        f'<span style="font-size:15px;font-weight:800;color:#c084fc;">{prev}</span>'
        '</div>'
        f'<div style="background:#0b1221;border:1px solid {c_rev};border-radius:10px;padding:7px 12px;display:flex;justify-content:space-between;align-items:center;">'
        '<div style="font-size:11px;font-weight:600;color:#cbd5e1;">0. PARA REVISAR</div>'
        f'<span style="font-size:13px;font-weight:700;color:#fbbf24;">{rev}</span>'
        '</div>'
        '</div>'
        '</div>'
        '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:16px;padding-top:12px;border-top:1px solid #1e293b;text-align:center;">'
        f'<div style="background:#020617;padding:8px;border-radius:8px;"><div style="font-size:10px;color:#64748b;text-transform:uppercase;">Clasificados</div><div style="font-size:17px;font-weight:800;color:#38bdf8;">{procesadas + total_directos}</div></div>'
        f'<div style="background:#020617;padding:8px;border-radius:8px;"><div style="font-size:10px;color:#64748b;text-transform:uppercase;">Pendientes IA</div><div style="font-size:17px;font-weight:800;color:#f8fafc;">{pendientes}</div></div>'
        f'<div style="background:#020617;padding:8px;border-radius:8px;"><div style="font-size:10px;color:#64748b;text-transform:uppercase;">Avance Lote</div><div style="font-size:17px;font-weight:800;color:#38ef7d;">{pct}%</div></div>'
        '</div>'
        f'<div style="background:#020617;border-radius:999px;height:8px;margin-top:12px;overflow:hidden;border:1px solid #1e293b;"><div style="width:{pct}%;height:100%;background:linear-gradient(90deg,#0284c7,#00f2fe,#38ef7d);"></div></div>'
        '</div>'
    )
    contenedor.markdown(html, unsafe_allow_html=True)


def procesar_carpeta(carpeta_objetivo, api_keys, hilos=4, rellenar_vacias=True):
    mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, todas_subcarpetas = crear_estructura_carpetas(carpeta_objetivo)
    fotos, archivos_mp = [], []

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

    carpeta_mp = os.path.join(carpeta_objetivo, "2. FORMATOS MP")
    for item_mp in archivos_mp:
        mover_sin_sobrescribir(item_mp, carpeta_mp)

    prompt = construir_prompt()
    carpeta_revisar = os.path.join(carpeta_objetivo, "0. PARA REVISAR")
    registros = []
    total_fotos = len(fotos)
    total_directos = len(archivos_mp)

    stats = {"f17": 0, "mp": total_directos, "prev": 0, "rev": 0, "procesadas": 0}
    panel_monitor = st.empty()
    render_monitor_futurista(panel_monitor, stats, total_fotos, total_directos)

    if total_fotos > 0:
        error_fatal = False
        with ThreadPoolExecutor(max_workers=hilos) as executor:
            futuros = {
                executor.submit(clasificar_con_rotacion, f, prompt, api_keys, idx): f
                for idx, f in enumerate(fotos)
            }
            for futuro in as_completed(futuros):
                ruta_foto, ruta_ia, info, analisis = futuro.result()
                nombre = os.path.basename(ruta_foto)
                stats["procesadas"] += 1

                if ruta_ia == "ERROR_FATAL":
                    st.error(f"Error de clave API: {info}")
                    error_fatal = True
                    executor.shutdown(wait=False, cancel_futures=True)
                    break

                if ruta_ia == "SATURADO":
                    mover_sin_sobrescribir(ruta_foto, carpeta_revisar)
                    stats["rev"] += 1
                    registros.append({
                        "Archivo": nombre,
                        "Destino": "0. PARA REVISAR (Sin cuota)",
                        "Análisis IA": info,
                        "Modelo / Key": "-"
                    })
                else:
                    carpeta_final = buscar_carpeta_destino(
                        ruta_ia, mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, carpeta_revisar
                    )
                    mover_sin_sobrescribir(ruta_foto, carpeta_final)
                    relativa = os.path.relpath(carpeta_final, carpeta_objetivo)

                    if relativa.startswith("1. F17"):
                        stats["f17"] += 1
                    elif relativa.startswith("2. FORMATOS MP"):
                        stats["mp"] += 1
                    elif relativa.startswith("3. MANTENIMIENTO"):
                        stats["prev"] += 1
                    else:
                        stats["rev"] += 1

                    registros.append({
                        "Archivo": nombre,
                        "Destino": relativa,
                        "Análisis IA": analisis or ruta_ia,
                        "Modelo / Key": info
                    })

                if stats["procesadas"] % 2 == 0 or stats["procesadas"] == total_fotos:
                    render_monitor_futurista(panel_monitor, stats, total_fotos, total_directos)

        if not error_fatal:
            render_monitor_futurista(panel_monitor, stats, total_fotos, total_directos)

    if rellenar_vacias:
        rellenar_carpetas_vacias(carpeta_objetivo, todas_subcarpetas)

    return registros, total_directos


# --- INTERFAZ WEB ---
st.title("📡 Ordenador Automático de Inspección Telecom")

with st.container(border=True):
    st.subheader("🔑 1. Configura tus API Keys de Google Gemini (Rotación Automática)")
    col_key, col_btn = st.columns([4, 1])
    with col_key:
        api_keys_raw = st.text_area(
            "Pega 1, 2 o 3 claves API (una por línea o separadas por coma). Si una agota sus tokens, salta automáticamente a la siguiente:",
            value=os.getenv("GEMINI_API_KEY", ""),
            height=90,
            placeholder="AIzaSyClave1...\nAIzaSyClave2...\nAIzaSyClave3..."
        )
    with col_btn:
        st.write("")
        st.write("")
        if st.button("🔍 Verificar Claves", use_container_width=True):
            lista_k = parsear_api_keys(api_keys_raw)
            if not lista_k:
                st.warning("Pega al menos una clave primero.")
            else:
                with st.spinner(f"Verificando {len(lista_k)} clave(s)..."):
                    res_keys = probar_api_keys(lista_k)
                for nombre_k, ok, msg in res_keys:
                    if ok:
                        st.success(f"✅ {nombre_k}: {msg}")
                    else:
                        st.error(f"❌ {nombre_k}: {msg}")

    c1, c2, c3 = st.columns([2, 2, 1])
    with c1:
        hilos_paralelos = st.slider(
            "⚡ Velocidad (Fotos simultáneas)",
            min_value=1,
            max_value=8,
            value=4,
            help="Con 2 o 3 claves API puedes subirlo a 6 u 8 para terminar 2,000 fotos en pocos minutos."
        )
    with c2:
        rellenar_no_aplica = st.checkbox("Rellenar carpetas vacías con 'NO APLICA.jpg'", value=True)
    with c3:
        st.caption(f"HEIC (iPhone): {'✅ Activo' if SOPORTE_HEIC else '⚠️ No instalado'}")

st.subheader("📂 2. Selecciona el método de carga")
tab_nube, tab_local = st.tabs(["☁️ Subir Archivos o ZIP (Navegador)", "💻 Ordenar Carpeta Local (Solo PC)"])

with tab_nube:
    st.markdown("Sube tus fotos, videos, PDFs, Excel o paquetes **.ZIP** y descarga todo ordenado.")
    nombre_estacion_nube = st.text_input(
        "Nombre de la Estación / Site (Opcional: si subes un ZIP, toma su nombre automáticamente):",
        placeholder="Ej: AV_DEL_EJERCITO_2026"
    )
    archivos_subidos = st.file_uploader(
        "Selecciona archivos o paquetes ZIP",
        accept_multiple_files=True,
        type=["zip", "jpg", "jpeg", "png", "webp", "bmp", "heic", "mp4", "mov", "avi", "mkv", "pdf", "xlsx", "xls", "csv", "docx"]
    )
    if st.button("🚀 Clasificar y Generar ZIP", type="primary"):
        lista_keys = parsear_api_keys(api_keys_raw)
        if not lista_keys:
            st.error("Pega al menos una Gemini API Key en el paso 1 antes de continuar.")
        elif not archivos_subidos:
            st.warning("Sube al menos un archivo o ZIP primero.")
        else:
            nombre_base_salida = nombre_estacion_nube.strip()
            if not nombre_base_salida:
                zips_subidos = [f.name for f in archivos_subidos if f.name.lower().endswith(".zip")]
                if zips_subidos:
                    nombre_base_salida = os.path.splitext(zips_subidos[0])[0]
                else:
                    nombre_base_salida = "Inspeccion_Telecom"

            for c_inv in ['\\', '/', ':', '*', '?', '"', '<', '>', '|']:
                nombre_base_salida = nombre_base_salida.replace(c_inv, "_")

            nombre_zip_final = f"{nombre_base_salida}_ORDENADO.zip"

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

            regs, n_mp_dir = procesar_carpeta(tmp_dir, lista_keys, hilos_paralelos, rellenar_no_aplica)

            with st.spinner("Empaquetando todas las carpetas en el ZIP final..."):
                with zipfile.ZipFile(tmp_zip_out, "w", zipfile.ZIP_STORED) as zf:
                    for raiz, dirs, files in os.walk(tmp_dir):
                        rel_dir = os.path.relpath(raiz, tmp_dir)
                        if rel_dir != ".":
                            zf.writestr(rel_dir.replace("\\", "/") + "/", "")
                        for file in files:
                            if file == "NO APLICA.jpg" and raiz == tmp_dir:
                                continue
                            full_path = os.path.join(raiz, file)
                            arcname = os.path.relpath(full_path, tmp_dir).replace("\\", "/")
                            zf.write(full_path, arcname)

            st.write(f"**Resumen:** {len(regs)} fotos analizadas | {n_mp_dir} archivos (videos/PDF/Excel) enviados directo a `2. FORMATOS MP`")
            if regs:
                st.dataframe(regs, use_container_width=True)

            with open(tmp_zip_out, "rb") as f_zip:
                st.download_button(
                    label=f"📥 Descargar {nombre_zip_final}",
                    data=f_zip,
                    file_name=nombre_zip_final,
                    mime="application/zip"
                )

with tab_local:
    st.markdown("**Solo funciona si ejecutas esta app en tu propia PC.** Ordena directo en tu disco duro sin límite de tamaño.")
    ruta_local = st.text_input("Ruta de la carpeta en tu PC:", placeholder=r"C:\Inspecciones\Site_Lima_01")
    if st.button("Ordenar Carpeta Local", type="primary"):
        lista_keys = parsear_api_keys(api_keys_raw)
        if not lista_keys:
            st.error("Pega al menos una Gemini API Key en el paso 1 antes de continuar.")
        elif not ruta_local or not os.path.isdir(ruta_local):
            st.error("La ruta ingresada no existe o no es una carpeta válida (si estás en Streamlit Cloud, usa la pestaña 'Subir Archivos o ZIP').")
        else:
            regs, n_mp_dir = procesar_carpeta(ruta_local, lista_keys, hilos_paralelos, rellenar_no_aplica)
            st.write(f"**Resumen:** {len(regs)} fotos analizadas | {n_mp_dir} archivos enviados directo a `2. FORMATOS MP`")
            if regs:
                st.dataframe(regs, use_container_width=True)

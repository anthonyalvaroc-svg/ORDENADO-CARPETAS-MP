# -*- coding: utf-8 -*-
import os
import shutil
import base64
import time
import json
import unicodedata
import textwrap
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


def parsear_api_keys(texto_claves):
    if not texto_claves:
        return []
    raw = texto_claves.replace(",", "\n").replace(";", "\n").splitlines()
    claves = []
    for c in raw:
        limpia = c.strip().strip('"').strip("'")
        if limpia and "PEGA_AQUI" not in limpia and limpia not in claves:
            claves.append(limpia)
    return claves


def probar_api_keys(lista_claves):
    resultados = []
    for idx, clave in enumerate(lista_claves, start=1):
        enmascarada = f"{clave[:6]}...{clave[-4:]}" if len(clave) > 10 else "***"
        try:
            url_models = f"https://generativelanguage.googleapis.com/v1beta/models?key={clave}"
            resp = requests.get(url_models, timeout=15)
            if resp.status_code == 200:
                resultados.append((idx, enmascarada, True, "Activa y validada"))
            elif resp.status_code in (400, 401, 403):
                resultados.append((idx, enmascarada, False, f"Clave inválida o sin permisos (HTTP {resp.status_code})"))
            elif resp.status_code == 429:
                resultados.append((idx, enmascarada, False, "Cuota agotada (HTTP 429)"))
            else:
                resultados.append((idx, enmascarada, False, f"Error HTTP {resp.status_code}"))
        except Exception as e:
            resultados.append((idx, enmascarada, False, f"Error de conexión: {str(e)[:40]}"))
    return resultados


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
        "Eres un ingeniero supervisor especialista en inspecciones y mantenimiento preventivo de telecomunicaciones.\n"
        "Analiza la imagen con detalle (lee textos en plumon, pantallas de GPS, winchas, brujulas, etiquetas y herramientas) "
        "y clasificala en UNA sola ruta exacta de la lista.\n\n"
        "REGLAS DE DESEMPATE ESTRICTAS:\n"
        "1. INTERVENCION vs INSPECCION: Si en la foto aparecen manos, tecnicos trabajando o herramientas ejecutando limpieza/medicion "
        "(escoba, brocha, spray, espatula, pinza amperimetrica, telurometro, nivel, brujula, wincha, medidor de espesor, cinta de adherencia) "
        "o texto escrito con plumon (azimut, letras A B C D), clasifica en '3. MANTENIMIENTO PREVENTIVO'.\n"
        "2. TOMA PASIVA: Si es una vista panoramica, general, estado estructural, etiqueta de fabrica o instalacion sin manos/herramientas "
        "ejecutando limpieza o medicion, clasifica en '1. F17-CARPETA DE FOTOS'.\n"
        "3. FORMATOS vs DIAGRAMAS: Hojas impresas firmadas (PETAR, ATS, SCTR, Check List, asistencia) van a '2. FORMATOS MP'. "
        "Dibujos a mano alzada de tableros o rutas van a las subcarpetas de Diagrama Unifilar o Diagrama de traslado.\n"
        "4. EVITA 'REVISAR': Solo responde 'REVISAR' si la foto esta totalmente borrosa, negra o no pertenece a un sitio telecom.\n\n"
        f"LISTA DE RUTAS VALIDAS:\n{lista_texto}\n\n"
        "Responde UNICAMENTE en formato JSON valido con esta estructura exacta:\n"
        '{"analisis": "breve descripcion de lo que ves en la foto", "ruta": "RUTA_EXACTA_DE_LA_LISTA"}'
    )


def preparar_imagen_base64(ruta_imagen, max_px=768):
    if ruta_imagen.lower().endswith(".heic") and not SOPORTE_HEIC:
        raise RuntimeError("Falta pillow-heif")
    with Image.open(ruta_imagen) as img:
        img = img.convert("RGB")
        img.thumbnail((max_px, max_px))
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=82)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")


def clasificar_con_gemini(ruta_imagen, prompt, lista_claves, indice_inicio=0, max_px=768):
    try:
        b64_data = preparar_imagen_base64(ruta_imagen, max_px=max_px)
    except Exception:
        return ruta_imagen, "REVISAR", "Error de lectura", "Error al abrir archivo"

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
    total_claves = len(lista_claves)

    for offset in range(total_claves):
        idx_clave = (indice_inicio + offset) % total_claves
        api_key = lista_claves[idx_clave]
        etiqueta_clave = f"Key #{idx_clave + 1}"

        for modelo in MODELOS_PERMITIDOS:
            url = f"{url_base}/{modelo}:generateContent?key={api_key}"
            try:
                resp = requests.post(url, json=payload, timeout=45)
                if resp.status_code != 200:
                    if resp.status_code in (401, 403, 429):
                        break
                    elif resp.status_code == 400:
                        return ruta_imagen, "REVISAR", "Imagen no procesable", "Imagen dañada"
                    time.sleep(1.5)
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
                        ruta_res = str(obj.get("ruta", "REVISAR")).strip()
                        analisis_res = str(obj.get("analisis", "")).strip()
                        return ruta_imagen, ruta_res, f"{modelo} ({etiqueta_clave})", analisis_res
                    except Exception:
                        lineas = [l.strip() for l in texto_final.splitlines() if l.strip()]
                        resultado = lineas[0].strip('"').strip("'") if lineas else "REVISAR"
                        return ruta_imagen, resultado, f"{modelo} ({etiqueta_clave})", "Texto directo"
            except Exception:
                time.sleep(1.5)

    return ruta_imagen, "SATURADO", "Todas las claves agotadas/ocupadas", "Sin respuesta"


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
        "arialbd.ttf",
        "arial.ttf"
    ]
    for ruta in rutas_fuentes:
        if os.path.exists(ruta):
            try:
                return ImageFont.truetype(ruta, tamano)
            except Exception:
                pass
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", tamano)
    except Exception:
        return ImageFont.load_default()


def rellenar_carpetas_vacias(carpeta_base, todas_subcarpetas):
    ruta_plantilla = os.path.join(carpeta_base, "NO APLICA.jpg")
    ancho, alto = 1200, 800
    img = Image.new("RGB", (ancho, alto), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    draw.rectangle([(30, 30), (ancho - 30, alto - 30)], outline=(220, 25, 25), width=16)

    font = obtener_fuente_grande(180)
    for texto, y_pos in [("NO", 170), ("APLICA", 430)]:
        bbox = draw.textbbox((0, 0), texto, font=font)
        text_w = bbox[2] - bbox[0]
        x_pos = (ancho - text_w) // 2
        draw.text((x_pos, y_pos), texto, fill=(220, 25, 25), font=font)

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


def renderizar_panel_futurista(contenedor, stats):
    total_fotos = stats["total_fotos"]
    total_directos_mp = stats["total_directos_mp"]
    total_archivos = stats["total_archivos"]
    procesados = stats["procesados"]
    pendientes = max(0, total_archivos - procesados)
    porcentaje = int((procesados / total_archivos) * 100) if total_archivos > 0 else 0

    c_f17 = stats["f17"]
    c_mp = stats["mp"]
    c_prev = stats["prev"]
    c_rev = stats["rev"]
    ultimo = stats.get("ultimo_archivo", "Esperando lote...")

    act_f17 = "active-card" if c_f17 > 0 else ""
    act_mp = "active-card" if c_mp > 0 else ""
    act_prev = "active-card" if c_prev > 0 else ""
    act_rev = "active-warn" if c_rev > 0 else ""

    html = textwrap.dedent(f"""
    <style>
    @keyframes pulseGlow {{
        0% {{ box-shadow: 0 0 12px rgba(0, 240, 255, 0.35), inset 0 0 8px rgba(0, 240, 255, 0.2); }}
        50% {{ box-shadow: 0 0 28px rgba(0, 240, 255, 0.8), inset 0 0 16px rgba(0, 240, 255, 0.45); }}
        100% {{ box-shadow: 0 0 12px rgba(0, 240, 255, 0.35), inset 0 0 8px rgba(0, 240, 255, 0.2); }}
    }}
    .cyber-panel {{
        background: linear-gradient(135deg, #070d17 0%, #0d192b 100%);
        border: 1px solid #1b365d;
        border-radius: 16px;
        padding: 22px;
        color: #e2e8f0;
        font-family: 'Segoe UI', Roboto, sans-serif;
        margin-bottom: 18px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.45);
    }}
    .cyber-grid {{
        display: grid;
        grid-template-columns: 1fr 180px 1.25fr;
        gap: 18px;
        align-items: center;
    }}
    @media (max-width: 850px) {{
        .cyber-grid {{ grid-template-columns: 1fr; }}
    }}
    .node-card {{
        background: rgba(15, 28, 48, 0.85);
        border: 1px solid #1e3a5f;
        border-radius: 12px;
        padding: 12px 16px;
        margin-bottom: 10px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        transition: all 0.3s ease;
    }}
    .active-card {{
        border-color: #00f0ff;
        background: rgba(0, 240, 255, 0.08);
        box-shadow: 0 0 14px rgba(0, 240, 255, 0.2);
    }}
    .active-warn {{
        border-color: #f59e0b;
        background: rgba(245, 158, 11, 0.08);
    }}
    .node-title {{
        font-size: 14px;
        font-weight: 600;
        color: #f8fafc;
    }}
    .node-sub {{
        font-size: 11px;
        color: #94a3b8;
        margin-top: 2px;
    }}
    .badge-num {{
        font-size: 16px;
        font-weight: 700;
        color: #00f0ff;
        background: rgba(0, 240, 255, 0.12);
        padding: 4px 12px;
        border-radius: 20px;
        border: 1px solid rgba(0, 240, 255, 0.3);
    }}
    .core-hub {{
        background: radial-gradient(circle, #0f2942 0%, #071324 100%);
        border: 2px solid #00f0ff;
        border-radius: 18px;
        padding: 20px 12px;
        text-align: center;
        animation: pulseGlow 2s infinite;
    }}
    .core-label {{
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        color: #38bdf8;
        margin-bottom: 4px;
    }}
    .core-pct {{
        font-size: 30px;
        font-weight: 800;
        color: #ffffff;
        text-shadow: 0 0 10px rgba(0, 240, 255, 0.7);
    }}
    .metrics-row {{
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 12px;
        margin-top: 18px;
        padding-top: 16px;
        border-top: 1px solid #1e293b;
        text-align: center;
    }}
    .metric-val {{
        font-size: 22px;
        font-weight: 700;
        color: #f8fafc;
    }}
    .metric-lbl {{
        font-size: 12px;
        color: #94a3b8;
    }}
    .progress-track {{
        width: 100%;
        height: 10px;
        background: #1e293b;
        border-radius: 10px;
        overflow: hidden;
        margin-top: 14px;
    }}
    .progress-fill {{
        height: 100%;
        width: {porcentaje}%;
        background: linear-gradient(90deg, #0284c7, #00f0ff);
        box-shadow: 0 0 12px #00f0ff;
        transition: width 0.3s ease;
    }}
    .status-ticker {{
        margin-top: 10px;
        font-size: 12px;
        color: #7dd3fc;
        text-align: right;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }}
    </style>

    <div class="cyber-panel">
        <div class="cyber-grid">
            <div>
                <div class="node-card">
                    <div>
                        <div class="node-title">🟢 Fotos de sitio (IA)</div>
                        <div class="node-sub">{total_fotos} fotos a clasificar</div>
                    </div>
                    <div class="badge-num">{total_fotos}</div>
                </div>
                <div class="node-card">
                    <div>
                        <div class="node-title">🔵 Videos, PDF y Excel</div>
                        <div class="node-sub">{total_directos_mp} arch. directos a MP</div>
                    </div>
                    <div class="badge-num">{total_directos_mp}</div>
                </div>
            </div>

            <div class="core-hub">
                <div class="core-label">⚡ Clasificador IA</div>
                <div class="core-pct">{porcentaje}%</div>
                <div class="node-sub" style="color:#bae6fd; margin-top:4px;">Motor Multi-Key</div>
            </div>

            <div>
                <div class="node-card {act_f17}">
                    <div>
                        <div class="node-title">1. F17-CARPETA DE FOTOS</div>
                        <div class="node-sub">Torre, accesos, pozos, vistas</div>
                    </div>
                    <div class="badge-num">{c_f17}</div>
                </div>
                <div class="node-card {act_mp}">
                    <div>
                        <div class="node-title">2. FORMATOS MP</div>
                        <div class="node-sub">Videos, PDF, Excel y formatos</div>
                    </div>
                    <div class="badge-num">{c_mp}</div>
                </div>
                <div class="node-card {act_prev}">
                    <div>
                        <div class="node-title">3. MANTENIMIENTO PREVENTIVO</div>
                        <div class="node-sub">Limpieza, torque, mediciones</div>
                    </div>
                    <div class="badge-num">{c_prev}</div>
                </div>
                <div class="node-card {act_rev}">
                    <div>
                        <div class="node-title">0. PARA REVISAR</div>
                        <div class="node-sub">No identificados</div>
                    </div>
                    <div class="badge-num" style="color:#fbbf24; border-color:rgba(251,191,36,0.4);">{c_rev}</div>
                </div>
            </div>
        </div>

        <div class="metrics-row">
            <div>
                <div class="metric-val" style="color:#00f0ff;">{procesados}</div>
                <div class="metric-lbl">Clasificados</div>
            </div>
            <div>
                <div class="metric-val">{pendientes}</div>
                <div class="metric-lbl">Pendientes</div>
            </div>
            <div>
                <div class="metric-val" style="color:#38bdf8;">{porcentaje}%</div>
                <div class="metric-lbl">Avance lote</div>
            </div>
        </div>

        <div class="progress-track">
            <div class="progress-fill"></div>
        </div>
        <div class="status-ticker">Procesando: {ultimo}</div>
    </div>
    """)
    contenedor.markdown(html, unsafe_allow_html=True)


def procesar_carpeta(carpeta_objetivo, lista_claves, hilos=4, rellenar_vacias=True, max_px=768):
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

    total_fotos = len(fotos)
    total_directos = len(directos_mp)
    total_archivos = total_fotos + total_directos

    stats = {
        "total_fotos": total_fotos,
        "total_directos_mp": total_directos,
        "total_archivos": total_archivos,
        "procesados": 0,
        "f17": 0,
        "mp": 0,
        "prev": 0,
        "rev": 0,
        "ultimo_archivo": "Enrutando videos, PDF y Excel a 2. FORMATOS MP..."
    }

    panel_visual = st.empty()
    renderizar_panel_futurista(panel_visual, stats)

    carpeta_mp = os.path.join(carpeta_objetivo, "2. FORMATOS MP")
    for item_mp in directos_mp:
        mover_sin_sobrescribir(item_mp, carpeta_mp)
        stats["procesados"] += 1
        stats["mp"] += 1
        stats["ultimo_archivo"] = os.path.basename(item_mp)
        if stats["procesados"] % 5 == 0 or stats["procesados"] == total_directos:
            renderizar_panel_futurista(panel_visual, stats)

    prompt = construir_prompt()
    carpeta_revisar = os.path.join(carpeta_objetivo, "0. PARA REVISAR")
    registros = []

    if total_fotos > 0:
        error_fatal = False
        with ThreadPoolExecutor(max_workers=hilos) as executor:
            futuros = {
                executor.submit(clasificar_con_gemini, f, prompt, lista_claves, idx, max_px): f
                for idx, f in enumerate(fotos)
            }
            for futuro in as_completed(futuros):
                ruta_foto, ruta_ia, info, analisis = futuro.result()
                nombre = os.path.basename(ruta_foto)
                stats["procesados"] += 1
                stats["ultimo_archivo"] = nombre

                if ruta_ia == "SATURADO":
                    registros.append({
                        "Archivo": nombre,
                        "Destino": "Pendiente (Claves agotadas)",
                        "Motor": info,
                        "Análisis IA": analisis
                    })
                    error_fatal = True
                else:
                    carpeta_final = buscar_carpeta_destino(
                        ruta_ia, mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, carpeta_revisar
                    )
                    mover_sin_sobrescribir(ruta_foto, carpeta_final)
                    relativa = os.path.relpath(carpeta_final, carpeta_objetivo)
                    registros.append({
                        "Archivo": nombre,
                        "Destino": relativa,
                        "Motor": info,
                        "Análisis IA": analisis
                    })

                    if relativa.startswith("1. F17"):
                        stats["f17"] += 1
                    elif relativa.startswith("2. FORMATOS MP"):
                        stats["mp"] += 1
                    elif relativa.startswith("3. MANTENIMIENTO"):
                        stats["prev"] += 1
                    else:
                        stats["rev"] += 1

                renderizar_panel_futurista(panel_visual, stats)

        if error_fatal:
            st.warning("⚠️ Algunas fotos quedaron pendientes porque todas las API Keys alcanzaron su límite temporal.")

    stats["ultimo_archivo"] = "¡Proceso finalizado al 100%!"
    renderizar_panel_futurista(panel_visual, stats)

    if rellenar_vacias:
        rellenar_carpetas_vacias(carpeta_objetivo, todas_subcarpetas)

    return registros, total_directos


# --- INTERFAZ WEB ---
st.title("📡 Ordenador Automático de Inspección Telecom")

with st.container(border=True):
    st.subheader("🔑 1. Configura tus Google Gemini API Keys (Rotación Automática)")
    col_key, col_btn = st.columns([4, 1], vertical_alignment="bottom")
    with col_key:
        api_keys_texto = st.text_area(
            "Pega 1, 2 o más API Keys (una por línea o separadas por coma). Si una se agota, salta a la siguiente:",
            value=os.getenv("GEMINI_API_KEY", ""),
            height=95,
            placeholder="AIzaSyClave1...\nAIzaSyClave2...\nAIzaSyClave3..."
        )
    with col_btn:
        verificar_btn = st.button("🔍 Verificar Claves", use_container_width=True)

    lista_claves_activas = parsear_api_keys(api_keys_texto)
    if lista_claves_activas:
        st.caption(f"✅ **{len(lista_claves_activas)} API Key(s)** cargadas y listas para rotación automática.")

    if verificar_btn:
        if not lista_claves_activas:
            st.warning("⚠️ Pega al menos una API Key en el cuadro superior.")
        else:
            with st.spinner("Probando todas las claves..."):
                res_claves = probar_api_keys(lista_claves_activas)
                for num, mask, ok, msg in res_claves:
                    if ok:
                        st.success(f"Key #{num} ({mask}): {msg}")
                    else:
                        st.error(f"Key #{num} ({mask}): {msg}")

with st.sidebar:
    st.header("⚙️ Ajustes de Proceso")
    hilos_paralelos = st.slider(
        "Velocidad (Fotos simultáneas)",
        min_value=1,
        max_value=8,
        value=4,
        help="Con 2 o 3 API Keys puedes subir esto a 6-8 hilos sin bloqueos."
    )
    calidad_analisis = st.radio(
        "Nitidez de lectura IA",
        options=["768px (Alta precisión - 0 tokens extra)", "1024px (Ultra detalle - Lectura fina)"],
        index=0
    )
    max_px_seleccionado = 768 if "768px" in calidad_analisis else 1024
    rellenar_no_aplica = st.checkbox("Rellenar carpetas vacías con 'NO APLICA.jpg'", value=True)
    st.divider()
    st.caption(f"Soporte HEIC (iPhone): {'✅ Activo' if SOPORTE_HEIC else '⚠️ No instalado'}")

st.subheader("📂 2. Selecciona el método de carga")
tab_nube, tab_local = st.tabs(["☁️ Subir Archivos o ZIP (Navegador)", "💻 Ordenar Carpeta Local (Solo PC)"])

with tab_nube:
    st.markdown("Sube fotos, videos, PDFs, Excel o paquetes **.ZIP** (hasta 10 GB en local) y descarga todo ordenado con el nombre de la estación.")
    nombre_estacion_nube = st.text_input(
        "Nombre de la Estación / Site (Opcional - si lo dejas vacío tomará el nombre del ZIP):",
        placeholder="Ej: 1. Palmeras Mantenimiento"
    )
    archivos_subidos = st.file_uploader(
        "Selecciona archivos o paquetes ZIP",
        accept_multiple_files=True,
        type=["zip", "jpg", "jpeg", "png", "webp", "bmp", "heic", "mp4", "mov", "avi", "mkv", "pdf", "xlsx", "xls", "csv", "docx"]
    )
    if st.button("🚀 Clasificar y Generar ZIP", type="primary"):
        if not lista_claves_activas:
            st.error("❌ Ingresa al menos una Gemini API Key en el paso 1.")
        elif not archivos_subidos:
            st.warning("⚠️ Sube al menos un archivo o ZIP primero.")
        else:
            # Determinar nombre base de la estación
            nombre_base_estacion = nombre_estacion_nube.strip()
            if not nombre_base_estacion:
                zips_subidos = [f.name for f in archivos_subidos if f.name.lower().endswith(".zip")]
                if zips_subidos:
                    nombre_base_estacion = os.path.splitext(zips_subidos[0])[0]
                else:
                    nombre_base_estacion = "Inspeccion_Telecom"

            # Limpiar caracteres inválidos en nombres de archivo
            nombre_limpio_zip = "".join(c for c in nombre_base_estacion if c not in r'\/:*?"<>|').strip()
            if not nombre_limpio_zip:
                nombre_limpio_zip = "Inspeccion_Telecom"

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

            regs, n_directos = procesar_carpeta(
                tmp_dir, lista_claves_activas, hilos_paralelos, rellenar_no_aplica, max_px_seleccionado
            )

            with st.spinner("Empaquetando carpetas finales (incluyendo carpetas vacías)..."):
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

            st.success(f"✅ **Resumen final ({nombre_limpio_zip}):** {len(regs)} fotos analizadas | {n_directos} archivos directos a 2. FORMATOS MP")
            if regs:
                st.dataframe(regs, use_container_width=True)

            with open(tmp_zip_out, "rb") as f_zip:
                st.download_button(
                    label=f"📥 Descargar {nombre_limpio_zip}_ORDENADO.zip",
                    data=f_zip,
                    file_name=f"{nombre_limpio_zip}_ORDENADO.zip",
                    mime="application/zip"
                )

with tab_local:
    st.markdown("**Ideal para lotes de 1,000 - 2,000 fotos en tu PC:** Ordena directo en tu disco duro sin subir archivos a internet.")
    ruta_local = st.text_input("Ruta de la carpeta con fotos:", placeholder=r"C:\Inspecciones\Site_Lima_01")
    if st.button("🚀 Ordenar Carpeta Local", type="primary"):
        if not lista_claves_activas:
            st.error("❌ Ingresa al menos una Gemini API Key en el paso 1.")
        elif not ruta_local or not os.path.isdir(ruta_local):
            st.error("❌ La ruta ingresada no existe o no es una carpeta válida (si estás en la nube, usa la pestaña 'Subir Archivos o ZIP').")
        else:
            regs, n_directos = procesar_carpeta(
                ruta_local, lista_claves_activas, hilos_paralelos, rellenar_no_aplica, max_px_seleccionado
            )
            st.success(f"✅ **Resumen final:** {len(regs)} fotos analizadas | {n_directos} archivos directos a 2. FORMATOS MP")
            if regs:
                st.dataframe(regs, use_container_width=True)

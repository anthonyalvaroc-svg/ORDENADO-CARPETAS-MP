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
from concurrent.futures import ThreadPoolExecutor, as_completed
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    SOPORTE_HEIC = True
except ImportError:
    SOPORTE_HEIC = False

st.set_page_config(page_title="Ordenador Telecom IA", page_icon="📡", layout="wide")

MODELOS_PERMITIDOS = [
    "gemini-3.5-flash",
    "gemini-3.8-flash"
]

CARPETAS_DESTINO = [
    "1. F17-CARPETA DE FOTOS",
    "2. FORMATOS MP",
    "3. MANTENIMIENTO PREVENTIVO",
    "4. VIDEOS",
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
EXTENSIONES_VIDEO = (".mp4", ".mov", ".avi", ".mkv", ".wmv", ".3gp")
EXTENSIONES_DOCUMENTO = (".pdf",)


def normalizar_texto(texto):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return " ".join(texto.lower().strip().split())


def probar_api_key(api_key):
    if not api_key or not api_key.strip():
        return False, "Por favor, pega tu API Key primero."
    url_base = "https://generativelanguage.googleapis.com/v1beta/models"
    payload = {
        "contents": [{"parts": [{"text": "Responde solo OK"}]}],
        "generationConfig": {"maxOutputTokens": 10}
    }
    for modelo in MODELOS_PERMITIDOS:
        url = f"{url_base}/{modelo}:generateContent?key={api_key.strip()}"
        try:
            resp = requests.post(url, json=payload, timeout=15)
            if resp.status_code == 200:
                return True, f"API Key válida y conectada correctamente ({modelo})."
            elif resp.status_code in (400, 401, 403):
                return False, f"API Key inválida o sin permisos (Error HTTP {resp.status_code}). Verifica tu clave."
            elif resp.status_code == 429:
                return True, f"API Key válida, pero temporalmente en límite de cuota (HTTP 429)."
        except Exception as e:
            return False, f"Error de conexión con Google: {e}"
    return False, "No se pudo validar la clave con los modelos configurados."


def crear_estructura_carpetas(carpeta_base):
    mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples = {}, {}, {}
    todas_subcarpetas = []

    for c in ["0. PARA REVISAR", "2. FORMATOS MP", "4. VIDEOS"]:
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
    lista_texto = "
".join(opciones)
    return (
        "Clasifica esta foto de inspeccion de telecomunicaciones en UNA sola ruta exacta de la lista:

"
        f"{lista_texto}

"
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


def clasificar_con_gemini(ruta_imagen, prompt, api_key):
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
    for modelo in MODELOS_PERMITIDOS:
        url = f"{url_base}/{modelo}:generateContent?key={api_key.strip()}"
        for intento in range(2):
            try:
                resp = requests.post(url, json=payload, timeout=45)
                if resp.status_code != 200:
                    if resp.status_code in (401, 403):
                        return ruta_imagen, "ERROR_KEY", f"API Key inválida (HTTP {resp.status_code})"
                    elif resp.status_code == 400:
                        return ruta_imagen, "REVISAR", "Imagen no procesable"
                    elif resp.status_code == 429:
                        time.sleep(8 * (intento + 1))
                        continue
                    time.sleep(2)
                    break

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
                    return ruta_imagen, resultado, modelo
                break
            except Exception:
                time.sleep(2)

    return ruta_imagen, "SATURADO", "Sin respuesta"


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


def rellenar_carpetas_vacias(carpeta_base, todas_subcarpetas):
    ruta_plantilla = os.path.join(carpeta_base, "NO APLICA.jpg")
    if not os.path.exists(ruta_plantilla):
        img = Image.new("RGB", (800, 560), color=(255, 255, 255))
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("arialbd.ttf", 110)
        except Exception:
            font = ImageFont.load_default()
        draw.text((140, 140), "NO", fill=(225, 25, 25), font=font)
        draw.text((140, 290), "APLICA", fill=(225, 25, 25), font=font)
        img.save(ruta_plantilla, format="JPEG", quality=90)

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


def procesar_carpeta(carpeta_objetivo, api_key, hilos=4, rellenar_vacias=True):
    mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, todas_subcarpetas = crear_estructura_carpetas(carpeta_objetivo)
    fotos, videos, documentos = [], [], []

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
            elif ext in EXTENSIONES_VIDEO:
                videos.append(ruta_completa)
            elif ext in EXTENSIONES_DOCUMENTO:
                documentos.append(ruta_completa)

    for v in videos:
        mover_sin_sobrescribir(v, os.path.join(carpeta_objetivo, "4. VIDEOS"))
    for d in documentos:
        mover_sin_sobrescribir(d, os.path.join(carpeta_objetivo, "2. FORMATOS MP"))

    prompt = construir_prompt()
    carpeta_revisar = os.path.join(carpeta_objetivo, "0. PARA REVISAR")
    registros = []
    total_fotos = len(fotos)

    if total_fotos > 0:
        barra = st.progress(0)
        estado = st.empty()
        completadas = 0
        error_fatal = False

        with ThreadPoolExecutor(max_workers=hilos) as executor:
            futuros = {executor.submit(clasificar_con_gemini, f, prompt, api_key): f for f in fotos}
            for futuro in as_completed(futuros):
                ruta_foto, ruta_ia, info = futuro.result()
                nombre = os.path.basename(ruta_foto)
                completadas += 1

                if ruta_ia == "ERROR_KEY":
                    st.error(info)
                    error_fatal = True
                    executor.shutdown(wait=False, cancel_futures=True)
                    break

                if ruta_ia == "SATURADO":
                    registros.append({"Archivo": nombre, "Destino": "Pendiente (Red ocupada)", "Modelo": info})
                else:
                    carpeta_final = buscar_carpeta_destino(
                        ruta_ia, mapa_rutas, mapa_normalizado, mapa_subcarpetas_simples, carpeta_revisar
                    )
                    mover_sin_sobrescribir(ruta_foto, carpeta_final)
                    relativa = os.path.relpath(carpeta_final, carpeta_objetivo)
                    registros.append({"Archivo": nombre, "Destino": relativa, "Modelo": info})

                barra.progress(completadas / total_fotos)
                if completadas % 5 == 0 or completadas == total_fotos:
                    estado.info(f"Procesando lote masivo: **{completadas} / {total_fotos}** fotos clasificadas...")

        if not error_fatal:
            estado.success(f"¡Lote completado! ({completadas} fotos analizadas)")

    if rellenar_vacias:
        rellenar_carpetas_vacias(carpeta_objetivo, todas_subcarpetas)

    return registros, len(videos), len(documentos)


# --- INTERFAZ WEB PRINCIPAL ---
st.title("📡 Ordenador Automático de Inspección Telecom")
st.markdown("Clasifica fotografías, videos y formatos de mantenimiento preventivo e inspecciones F17.")

# Barra superior destacada para la API Key del usuario
with st.container(border=True):
    col_key, col_btn = st.columns([4, 1], vertical_alignment="bottom")
    with col_key:
        api_key_input = st.text_input(
            "🔑 Paso 1: Pega tu Gemini API Key (cada usuario usa su propia clave)",
            placeholder="AIzaSy...",
            type="password",
            help="Obtén tu clave gratis en Google AI Studio (aistudio.google.com). No se guarda en el servidor."
        )
    with col_btn:
        btn_probar = st.button("Verificar Clave", use_container_width=True)

    if btn_probar:
        with st.spinner("Verificando conexión con Gemini..."):
            es_valida, mensaje = probar_api_key(api_key_input)
            if es_valida:
                st.success(mensaje)
            else:
                st.error(mensaje)

# Opciones avanzadas en el panel lateral
with st.sidebar:
    st.header("Opciones Avanzadas")
    hilos_paralelos = st.slider(
        "Velocidad (Fotos simultáneas)",
        min_value=1,
        max_value=8,
        value=4,
        help="Para lotes de 1,000 a 2,000 fotos se recomienda 4 a 6 hilos."
    )
    rellenar_no_aplica = st.checkbox("Rellenar carpetas vacías con 'NO APLICA.jpg'", value=True)
    st.divider()
    st.caption(f"Soporte HEIC (iPhone): {'✅ Activo' if SOPORTE_HEIC else '⚠️ No instalado'}")

# Pestañas de trabajo
tab_nube, tab_local = st.tabs([
    "☁️ Modo Subir Archivos / ZIP (Hasta 10 GB)",
    "💻 Modo Carpeta Local (PC - Sin límite de GB)"
])

with tab_nube:
    st.markdown("Sube uno o varios archivos **.ZIP** (o fotos/videos sueltos) de hasta **10 GB** y descarga todo ordenado.")
    archivos_subidos = st.file_uploader(
        "Selecciona archivos o paquetes ZIP",
        accept_multiple_files=True,
        type=["zip", "jpg", "jpeg", "png", "webp", "bmp", "heic", "mp4", "mov", "avi", "pdf"]
    )
    if st.button("Clasificar y Generar ZIP", type="primary"):
        if not api_key_input or not api_key_input.strip():
            st.error("⚠️ Primero pega tu Gemini API Key en el recuadro superior.")
        elif not archivos_subidos:
            st.warning("Sube al menos un archivo o ZIP primero.")
        else:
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

            regs, n_vid, n_pdf = procesar_carpeta(tmp_dir, api_key_input, hilos_paralelos, rellenar_no_aplica)

            with st.spinner("Empaquetando carpetas finales sin saturar memoria..."):
                with zipfile.ZipFile(tmp_zip_out, "w", zipfile.ZIP_STORED) as zf:
                    for raiz, _, files in os.walk(tmp_dir):
                        for file in files:
                            if file == "NO APLICA.jpg" and raiz == tmp_dir:
                                continue
                            full_path = os.path.join(raiz, file)
                            arcname = os.path.relpath(full_path, tmp_dir)
                            zf.write(full_path, arcname)

            st.write(f"**Resumen:** {len(regs)} fotos | {n_pdf} PDFs | {n_vid} videos")
            if regs:
                st.dataframe(regs, use_container_width=True)

            with open(tmp_zip_out, "rb") as f_zip:
                st.download_button(
                    label="📥 Descargar Inspección Ordenada (.ZIP)",
                    data=f_zip,
                    file_name="Inspeccion_Ordenada.zip",
                    mime="application/zip"
                )

with tab_local:
    st.markdown("**Recomendado para 1,000 - 2,000 fotos en tu propia PC:** Ordena directo en tu disco duro en pocos minutos.")
    ruta_local = st.text_input("Ruta de la carpeta con fotos:", placeholder=r"C:\Inspecciones\Site_Lima_01")
    if st.button("Ordenar Carpeta Local", type="primary"):
        if not api_key_input or not api_key_input.strip():
            st.error("⚠️ Primero pega tu Gemini API Key en el recuadro superior.")
        elif not ruta_local or not os.path.isdir(ruta_local):
            st.error("La ruta ingresada no existe o no es una carpeta válida.")
        else:
            regs, n_vid, n_pdf = procesar_carpeta(ruta_local, api_key_input, hilos_paralelos, rellenar_no_aplica)
            st.write(f"**Resumen:** {len(regs)} fotos | {n_pdf} PDFs | {n_vid} videos")
            if regs:
                st.dataframe(regs, use_container_width=True)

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
        "1. Personal con EPPs & Equipos utilizados | FOTO DE PERSONAL CON EPPS Y CHARLA DE 5 MINUTOS, EQUIPOS UTILIZADOS, TELUROMETRO, PINZA, DESARMADORES, BRUJULA, ETC.",
        "2. Altura de torre | FOTO DE ARRIBA HACIA ABAJO, DE ABAJO HACIA ARRIBA. INCLUYE ALTURA TORRE + BASE, ROLDANA SUPERIOR E INFERIOR.",
        "3. Medida de pedestal | FOTO PANORAMICA DE ALTURA, LARGO Y ANCHO DEL PEDESTAL CON WINCHA.",
        "4. Limpieza de fanales | FOTOS LIMPIEZA DE FANALES Y FOTOCELDA.",
        "5. Limpieza de pozos | FOTOS LIMPIEZA DE POZOS TIERRA, INCLUYE PINTADO.",
        "6. Limpieza del site y Polimero | FOTOS DE LIMPIEZA DE PISOS, PAREDES, ESCALERILLA, BASTIDORES, POLIMERO O PVC EN TORRE.",
        "7. Trabajo en contador | FOTOS PANORAMICA, LIMPIEZA Y MEDICION DE CONTADORES.",
        "8. Aceitado en chapas y bisagras | FOTOS DE LIMPIEZA Y ACEITADO DE CHAPAS, BISAGRAS DE TODAS LAS PUERTAS EN SITE.",
        "9. Validacion de diagrama unifilar de tableros | FOTOS DIBUJAR EN HOJA EL DIAGRAMA ACTUAL DESDE SUMINISTRO HACIA TABLEROS INCLUYE TODAS LAS LLAVES.",
        "10. Prueba de espesor | FOTOS DE ESPESOR DE PINTURA Y GALVANIZADO EN VALOR mils EN VARIAS PARTES DE LA TORRE.",
        "11. Prueba de adherencia | FOTOS DE CORTE, CINTA CERRADA, CINTA ABIERTA EN VARIAS PARTES DE LA TORRE.",
        "12. Limpieza y engrase de BT | FOTOS ANTES, CON ESPATULA Y DESPUES ENGRASADO DE TODAS LAS BARRAS EN PISO Y TORRE.",
        "13. Mantenimiento de tableros | FOTOS DE LIMPIEZA CON BROCHA Y TORQUE DE TODOS LOS TABLEROS EN LA ESTACION.",
        "14. Medicion de tableros | FOTOS DE MEDICIONES DE AMPERIOS (R, S, T) Y VOLTAJE (RS, RT, ST) EN I.G. Y SALIDA DE EQUIPOS O TABLERO OPERADOR.",
        "15. Limpieza de pedestal | FOTOS DE LIMPIEZA CON ESCOBA EN PEDESTAL Y BASE DE VIENTOS U ARRIOSTRES.",
        "16. Mantenimiento y medidas de equipos en piso | FOTOS DE MANTENIMIENTO DE LIMPIEZA CON ESCOBA Y MEDICION CON WINCHA DE TODOS LOS EQUIPOS EN PISO (ANCHO, LARGO Y ALTURA).",
        "17. Brujula | FOTOS DE BRUJULA Y ESCRITO CON PLUMON EL AZIMUT EN LA PATA DE TORRE.",
        "18. GPS | FOTOS PANORAMICA Y DE CERCA A GPS EN BASE DE TORRE, QUE SE NOTE LAS COORDENADAS (GRADOS, MINUTOS Y SEGUNDOS).",
        "19. Altura de edificio | ALTURA EDIFICIO, ALTURA PARAPETO, ALTURA ESCALERA AZOTEA.",
        "20. Uso de nivel | FOTO PANORAMICA DE NIVEL EN MONTANTE DE TORRE, EN TORRE VENTADA, MASTIL Y AUTOSOPORTADA, MONOPOLO.",
        "21. Aplicacion de spray | FOTO APLICACION EN ACCESORIOS DE LINEA DE VIDA, ACCESORIOS DE VIENTOS, GRAMPAS Y GRILLETES SI ESTAN OXIDADOS.",
        "22. Soportes vacios en torre, mastil, altura y azimut | FOTOS PANORAMICA DE TUBO, FOTO DE MEDIDA DE TUBO, AZIMUT, ALTURA EJE DE TUBO DE TODOS LOS SOPORTES VACIOS.",
        "23. Vistas de las cordenadas de cada arista del site | FOTOS PANORAMICA DE GPS EN CADA ESQUINA DE SALA EQUIPOS, ESCRIBIR CON PLUMON A, B, C, D.",
        "24. Vistas de las medidas del perimetro del site | FOTOS PANORAMICA Y CERCA DE MEDIDA DE WINCHA DE ANCHO, LARGO Y ALTURA DE SALA DE EQUIPO.",
        "25. Mantenimiento de ramas y hojas del monopolo | FOTOS DE LIMPIEZA DE OJOS Y CAMBIO DE CINTILLO DE HOJAS EN MIMETIZADO SI APLICA.",
        "26. Mantenimiento de aires forzados y video de funcionamiento | FOTOS DE PANORAMICA, LIMPIEZA, PLACAS, MEDICION DE INYECTOR Y EXTRACTOR, FOTOS EXTERIOR DE EXTRACTOR Y LIMPIEZA REJILLA.",
        "27. Altura soporte ocupados | FOTOS PANORAMICA DE ALTURA DE EJE DE SOPORTES OCUPADOS. ESCRIBIR QUE OPERADOR Y EQUIPO ESTA EN ESE SOPORTE.",
        "28. Vista de Azotea | FOTOS PANORAMICA DE AZOTEA DE PROPIETARIO POR LOS 4 LADOS.",
        "29. Vista de Limpieza exterior 4 lados | FOTOS DE LIMPIEZA EXTERIOR, LIMPIAR BASURA Y MALEZA 1 METRO Y MEDIO APROX. FOTOS DE ANTES Y DESPUES.",
        "30. Fotos del mtto de video camara | FOTOS DE LIMPIEZA DE CAMARA, TORQUE TABLERO. REINICIAR CAMARA SI REQUIERE, VERIFICAR FUNCIONAMIENTO."
    ],
    "1. F17-CARPETA DE FOTOS": [
        "1. Caminos | FOTOS CAMINOS, CALLES DESDE CUSTODIO HACIA SITE, INCLUYE CAMINATA HACIA CERRO.",
        "2. Edificio & Cercos | FOTOS PANORAMICAS DEL EDIFICIO O SITE POR LOS 4 LADOS.",
        "3. Medidor & Tableros & Contadores | FOTOS PANORAMICAS DE LOS TABLEROS, SUMINISTROS Y CONTADORES.",
        "4. Accesos & Puertas | FOTOS DE ACCESO A EDIFICIO, PUERTAS, ESCALERAS INCLUYE LLAVES O CANDADOS.",
        "5. Base de torre & Linea de Vida | FOTOS DE PEDESTAL DE TORRE Y BASE DE VIENTOS O ARRIOSTRES POR LOS 4 LADOS.",
        "6. Equipos en piso & Losas | FOTOS PANORAMICOS DE GABINETES INCLUYE PLATAFORMA, MODULOS, GPS EN PISO.",
        "7. Sistema de puesta a tierra | FOTOS DE BARRAS EN PISO Y TORRE. CABLE DE BAJADA DE ATERRAMIENTO. PARARAYO Y CABLE DE BAJADA. POZOS TIERRA LIMPIEZA Y MEDICIONES.",
        "8. Portacables & Escalerillas rack | FOTOS DE ESCALERILLA EN PISO Y TORRE.",
        "9. Sistema de balizamiento | FOTOS DE FANALES, FOTOCELDA, CABLE VULCANIZADO, LIMPIEZA DE FANALES Y PRUEBA DE FUNCIONAMIENTO.",
        "10. Equipos en torre | FOTOS PANORAMICO DE EQUIPOS, ETIQUETA, CABLES, INICIO Y FIN DE SOPORTES, MEDICION DE TUBO, ALTURA DE EQUIPO.",
        "11. Vista encima de torre | FOTOS DE TORRES HACIA ABAJO POR LOS 4 LADOS.",
        "12. Vista panoramica de torre | FOTOS PANORAMICO DE TORRE INCLUYE ZOOM DE AREA DE ROLDANA POR LOS 4 LADOS.",
        "13. Vista de site general | FOTOS GENERALES, PISOS, PAREDES, EQUIPOS, LETRERO, LUMINARIAS, TOMACORRIENTES, TECHOS, SOPORTES.",
        "14. Transformadores & Postes | FOTOS DE POSTES DE ACOMETIDA, FOTOS DE POSTE DE TRANSFORMADOR INCLUYE ZOOM A TRANSFORMADOR.",
        "15. Vistas de 30 encima de torre cada foto SMB | FOTOS EN HORIZONTAL 12 FOTOS CADA 30 GRADOS, FOTOS BARRIDO 0 A 180 Y 180 A 360 (3 RONDAS).",
        "16. Generadores | FOTOS DE GENERADORES, TANQUE COMBUSTIBLE, FOTOS DE AREA DE GENERADOR.",
        "17. Estado de torre | FOTOS DE ANGULOS, PERNERIA Y PRUEBA DE TORQUE, ESTADO DE PINTURA. VERIFICAR CORROSION Y FALTANTES.",
        "18. Vista panoramica de la estacion por dentro y fuera | FOTOS PANORAMICAS DE PAREDES POR DENTRO Y FUERA POR 4 LADOS.",
        "19. Vista de ingreso de Fibra Optica, identificar Operador, abrir cajas de pase | FOTOS ETIQUETAR OPERADOR FIBRA OPTICA, FOTOS DE RECORRIDO, CAMARAS.",
        "20. Diagrama Unifilar desde Medidor hasta tableros | DIBUJAR DIAGRAMA DE RECORRIDO DE SUMINISTRO ATP HACIA TABLERO ATP.",
        "21. Diagrama Unifilar de Tableros | DIBUJAR DIAGRAMA DE RECORRIDO DE SUMINISTRO OPERADOR HACIA TABLERO OPERADOR.",
        "22. Diagrama de traslado desde Provincia al site | ESCRIBIR EL RECORRIDO DE LA RUTA DESDE EL CUSTODIO HACIA EL SITE, ZONAS PUNTUALES Y TIEMPO.",
        "23. Vista de concertina | FOTOS VERIFICAR CORROSION Y CORTADO DE CONCERTINA, INCLUYE REPARAR CONCERTINA. FOTO ANTES Y DESPUES.",
        "24. Vista de buzones abiertos y cerrados | FOTOS DE BUZONES ABIERTO Y CERRADO, FIBRA OPTICA, LLAVE Y CANDADO, LIMPIEZA DE BUZONES.",
        "25. Etiquetado de llaves y video de validacion | FOTOS DE LLAVES SUELTAS DEL MANOJO Y ETIQUETADO EN PISO. VIDEO FUNCIONAMIENTO DE LA LLAVE EN LA PUERTA PRINCIPAL DEL SITE.",
        "26. Estado de polimero, pvc, persiana, radomo, etc | FOTOS PANORAMICA DE POLIMERO O PVC, PERNERIA, EMPALMES, PINTURA.",
        "27. Vista de luminarias en poste, site, arqueta | FOTOS DE LUMINARIAS APAGADAS Y PRENDIDAS EN SALA EQUIPOS Y POSTE SI APLICA.",
        "28. Fotos de gestion ambiental | FOTOS DE CHARLA Y PERSONAL CON EPPS, SENALIZACION Y GESTION DE RESIDUOS, USO DE EPPS DE TECNICO.",
        "29. Fotos de cambio de bateria | FOTOS Y VIDEOS DE PROCESO DE CAMBIO DE BATERIA, MEDICION DE BATERIA. VIDEO FUNCIONAMIENTO DE CANDADO NUEVO."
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
    lineas = texto_claves.replace(",", "\n").replace(";", "\n").splitlines()
    claves = []
    for l in lineas:
        c = l.strip()
        if c and c not in claves:
            claves.append(c)
    return claves


def probar_api_key(clave):
    url_models = f"https://generativelanguage.googleapis.com/v1beta/models?key={clave.strip()}"
    try:
        resp = requests.get(url_models, timeout=12)
        if resp.status_code == 200:
            data = resp.json()
            modelos_disp = [m.get("name", "").replace("models/", "") for m in data.get("models", [])]
            compatibles = [m for m in MODELOS_PERMITIDOS if m in modelos_disp]
            if compatibles:
                return True, f"Activa (Modelos listos: {', '.join(compatibles)})"
            return True, "Activa (Con acceso a Gemini)"
        elif resp.status_code in (400, 401, 403):
            return False, f"Clave inválida o sin permisos (HTTP {resp.status_code})"
        elif resp.status_code == 429:
            return False, "Cuota agotada temporalmente (HTTP 429)"
        return False, f"Respuesta inesperada HTTP {resp.status_code}"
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
        "2. FORMATOS MP -> Foto escaneada o foto de hoja impresa/escrita de formatos de seguridad o gestion firmados: PETAR, ATS, SCTR, Check List de EPPs/herramientas, registro de asistencia de charla de 5 minutos o formatos administrativos. NO diagramas unifilares dibujados ni fotos de personas en campo."
    ]
    for padre, subs in ESTRUCTURA.items():
        for s in subs:
            nombre_ruta, criterio = [x.strip() for x in s.split(" | ", 1)]
            opciones.append(f"{padre}/{nombre_ruta} -> {criterio}")
    lista_texto = "\n".join(opciones)
    return (
        "Eres un ingeniero supervisor experto en auditoria de mantenimiento preventivo e inspecciones F17 de estaciones base de telecomunicaciones.\n"
        "Analiza la fotografia siguiendo estas REGLAS ESTRICTAS DE CLASIFICACION Y DESEMPATE:\n"
        "1. REGLA DE INTERVENCION (3. MANTENIMIENTO PREVENTIVO): Si en la foto se ven manos, tecnicos trabajando, herramientas en uso (escoba, brocha, spray, espatula, pinza amperimetrica, telurometro, nivel de burbuja, brujula, wincha midiendo, medidor de espesor mils, cinta de adherencia) o texto escrito con plumon (azimut, letras A B C D, operador/equipo en soporte) -> clasificala dentro de '3. MANTENIMIENTO PREVENTIVO/...'.\n"
        "2. REGLA DE INSPECCION PASIVA (1. F17-CARPETA DE FOTOS): Si la foto muestra el estado general, panoramica sin herramientas ni limpieza activa, etiqueta de fabrica, vistas de 30 grados desde arriba de torre, barrido de horizonte, caminos, concertina, buzones, luminarias o llaves sueltas en piso -> clasificala dentro de '1. F17-CARPETA DE FOTOS/...'.\n"
        "3. REGLA DE DOCUMENTOS Y DIAGRAMAS: Si es formato administrativo impreso/firmado (PETAR, ATS, SCTR, Check List) -> '2. FORMATOS MP'. Si es un dibujo a mano alzada de circuito electrico o ruta de traslado -> elige la subcarpeta exacta de Diagrama Unifilar o Diagrama de traslado en '1. F17-CARPETA DE FOTOS' o '3. MANTENIMIENTO PREVENTIVO'.\n"
        "4. EVITA 'REVISAR': Solo usa 'REVISAR' si la imagen es completamente negra, borrosa ilegible o ajena a telecomunicaciones.\n\n"
        "LISTA DE RUTAS EXACTAS PERMITIDAS:\n"
        f"{lista_texto}\n\n"
        "Responde UNICAMENTE con un objeto JSON valido con exactamente estas dos claves:\n"
        '{"analisis": "breve descripcion de 10 palabras de lo que ves en la foto", "ruta": "RUTA_EXACTA_DE_LA_LISTA"}'
    )


def preparar_imagen_base64(ruta_imagen):
    if ruta_imagen.lower().endswith(".heic") and not SOPORTE_HEIC:
        raise RuntimeError("Falta pillow-heif")
    with Image.open(ruta_imagen) as img:
        img = img.convert("RGB")
        # 768x768 mantiene 258 tokens en Gemini (0 gasto extra) y permite leer textos, GPS, wincha y plumon
        img.thumbnail((768, 768))
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=82)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")


class GestorClavesAPI:
    def __init__(self, lista_claves):
        self.claves = list(lista_claves)
        self.indice = 0
        self.agotadas = set()
        self.lock = threading.Lock()

    def obtener_siguiente(self):
        with self.lock:
            disponibles = [i for i in range(len(self.claves)) if i not in self.agotadas]
            if not disponibles:
                return None, None
            for _ in range(len(self.claves)):
                idx = self.indice % len(self.claves)
                self.indice += 1
                if idx not in self.agotadas:
                    return idx, self.claves[idx]
            return None, None

    def marcar_agotada(self, idx):
        with self.lock:
            self.agotadas.add(idx)


def extraer_ruta_de_respuesta(texto_crudo):
    limpio = texto_crudo.strip()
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
    lineas = [l.strip().strip('"').strip("'") for l in limpio.splitlines() if l.strip()]
    return (lineas[0] if lineas else "REVISAR"), "Clasificación directa"


def clasificar_con_gemini(ruta_imagen, prompt, gestor_keys):
    try:
        b64_data = preparar_imagen_base64(ruta_imagen)
    except Exception:
        return ruta_imagen, "REVISAR", "No se pudo leer la imagen", "-"

    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": "image/jpeg", "data": b64_data}}
            ]
        }],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 1024,
            "responseMimeType": "application/json"
        }
    }

    url_base = "https://generativelanguage.googleapis.com/v1beta/models"
    reintentos_429 = 0

    while True:
        idx_key, api_key = gestor_keys.obtener_siguiente()
        if api_key is None:
            return ruta_imagen, "SIN_CUOTA", "Todas las API Keys agotaron su cuota", "-"

        etiqueta_key = f"Key #{idx_key + 1}"
        salto_a_siguiente_key = False

        for modelo in MODELOS_PERMITIDOS:
            url = f"{url_base}/{modelo}:generateContent?key={api_key.strip()}"
            try:
                resp = requests.post(url, json=payload, timeout=45)

                if resp.status_code != 200:
                    if resp.status_code in (401, 403):
                        gestor_keys.marcar_agotada(idx_key)
                        salto_a_siguiente_key = True
                        break
                    elif resp.status_code == 429:
                        reintentos_429 += 1
                        if len(gestor_keys.claves) > 1 and reintentos_429 <= len(gestor_keys.claves) * 2:
                            salto_a_siguiente_key = True
                            time.sleep(2)
                            break
                        elif reintentos_429 <= 3:
                            # Espera inteligente de 12s para que se recargue el límite por minuto (RPM)
                            time.sleep(12)
                            continue
                        else:
                            gestor_keys.marcar_agotada(idx_key)
                            salto_a_siguiente_key = True
                            break
                    elif resp.status_code == 400:
                        return ruta_imagen, "REVISAR", "Imagen no procesable (HTTP 400)", etiqueta_key
                    time.sleep(2)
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
                    ruta_detectada, analisis = extraer_ruta_de_respuesta(texto_final)
                    return ruta_imagen, ruta_detectada, analisis, f"{modelo} ({etiqueta_key})"

            except Exception:
                time.sleep(2)

        if not salto_a_siguiente_key:
            return ruta_imagen, "SATURADO", "Error de red / tiempo agotado", etiqueta_key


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


def obtener_fuente_grande(tamano):
    rutas_fuentes = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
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
        try:
            return ImageFont.load_default(size=tamano)
        except TypeError:
            return ImageFont.load_default()


def generar_imagen_no_aplica(ruta_plantilla):
    ancho, alto = 1200, 800
    img = Image.new("RGB", (ancho, alto), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    draw.rectangle([25, 25, ancho - 25, alto - 25], outline=(220, 30, 30), width=14)
    font = obtener_fuente_grande(175)

    for texto, y_pos in [("NO", 175), ("APLICA", 435)]:
        bbox = draw.textbbox((0, 0), texto, font=font)
        texto_ancho = bbox[2] - bbox[0]
        x_pos = (ancho - texto_ancho) // 2
        draw.text((x_pos, y_pos), texto, fill=(220, 30, 30), font=font)

    img.save(ruta_plantilla, format="JPEG", quality=92)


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


def renderizar_panel_futurista(total_fotos, total_otros, procesados, conteos, activo=True):
    pct = int((procesados / total_fotos) * 100) if total_fotos > 0 else 100
    pendientes = max(0, total_fotos - procesados)
    pulso_css = "animation: pulseGlow 1.8s infinite;" if activo else ""

    html = (
        "<style>"
        "@keyframes pulseGlow { 0% { box-shadow: 0 0 12px rgba(0,229,255,0.25); } 50% { box-shadow: 0 0 28px rgba(0,229,255,0.75); } 100% { box-shadow: 0 0 12px rgba(0,229,255,0.25); } }"
        ".cyber-panel { background: linear-gradient(135deg, #070d19 0%, #0d192e 50%, #070d19 100%); border: 1px solid #1e3a5f; border-radius: 16px; padding: 22px; color: #e2e8f0; font-family: sans-serif; margin-bottom: 16px; }"
        ".cyber-grid { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px; }"
        ".cyber-col { flex: 1; min-width: 220px; display: flex; flex-direction: column; gap: 12px; }"
        ".cyber-card { background: rgba(15, 28, 50, 0.85); border: 1px solid #1e3a5f; border-radius: 12px; padding: 12px 16px; display: flex; justify-content: space-between; align-items: center; }"
        ".cyber-card-active { border-color: #00e5ff; box-shadow: 0 0 12px rgba(0,229,255,0.2); }"
        ".cyber-badge { background: rgba(0,229,255,0.12); color: #00e5ff; border: 1px solid rgba(0,229,255,0.35); padding: 4px 12px; border-radius: 8px; font-weight: 700; font-size: 16px; }"
        ".cyber-badge-warn { background: rgba(245,158,11,0.15); color: #fbbf24; border-color: rgba(245,158,11,0.4); }"
        ".cyber-core-wrap { flex: 0 0 175px; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }"
        f".cyber-core {{ width: 135px; height: 135px; border-radius: 50%; background: radial-gradient(circle, #0f294a 0%, #060d1a 75%); border: 3px solid #00e5ff; display: flex; flex-direction: column; align-items: center; justify-content: center; {pulso_css} }}"
        ".cyber-stats { display: flex; gap: 12px; margin-top: 18px; }"
        ".cyber-stat-box { flex: 1; background: rgba(10, 19, 36, 0.9); border: 1px solid #1b3152; border-radius: 10px; padding: 10px; text-align: center; }"
        ".cyber-bar-bg { width: 100%; height: 8px; background: #10203a; border-radius: 99px; margin-top: 14px; overflow: hidden; }"
        f".cyber-bar-fill {{ width: {pct}%; height: 100%; background: linear-gradient(90deg, #00e5ff, #10b981); border-radius: 99px; transition: width 0.3s ease; }}"
        "</style>"
        "<div class='cyber-panel'>"
        "<div class='cyber-grid'>"
        "<div class='cyber-col'>"
        "<div class='cyber-card'>"
        f"<div><div style='font-weight:600;color:#f8fafc;'>📷 Fotos de sitio (IA)</div><div style='font-size:12px;color:#94a3b8;'>{total_fotos} fotos a clasificar</div></div>"
        f"<div class='cyber-badge'>{total_fotos}</div>"
        "</div>"
        "<div class='cyber-card'>"
        f"<div><div style='font-weight:600;color:#f8fafc;'>🗂️ Videos, PDF y Excel</div><div style='font-size:12px;color:#94a3b8;'>{total_otros} arch. directos a MP</div></div>"
        f"<div class='cyber-badge'>{total_otros}</div>"
        "</div>"
        "</div>"
        "<div class='cyber-core-wrap'>"
        "<div class='cyber-core'>"
        "<div style='font-size:11px;letter-spacing:1.5px;color:#38bdf8;font-weight:700;'>GEMINI IA</div>"
        f"<div style='font-size:28px;font-weight:800;color:#ffffff;line-height:1.1;'>{pct}%</div>"
        "<div style='font-size:11px;color:#94a3b8;'>Clasificador</div>"
        "</div>"
        "</div>"
        "<div class='cyber-col'>"
        f"<div class='cyber-card {'cyber-card-active' if conteos['F17'] > 0 else ''}'>"
        "<div><div style='font-weight:600;color:#f8fafc;'>1. F17-CARPETA DE FOTOS</div><div style='font-size:12px;color:#94a3b8;'>29 subcarpetas técnicas</div></div>"
        f"<div class='cyber-badge'>{conteos['F17']}</div>"
        "</div>"
        f"<div class='cyber-card {'cyber-card-active' if conteos['MP_DOC'] > 0 else ''}'>"
        "<div><div style='font-weight:600;color:#f8fafc;'>2. FORMATOS MP</div><div style='font-size:12px;color:#94a3b8;'>Formatos, Videos, PDF y Excel</div></div>"
        f"<div class='cyber-badge'>{conteos['MP_DOC']}</div>"
        "</div>"
        f"<div class='cyber-card {'cyber-card-active' if conteos['MP'] > 0 else ''}'>"
        "<div><div style='font-weight:600;color:#f8fafc;'>3. MANTENIMIENTO PREVENTIVO</div><div style='font-size:12px;color:#94a3b8;'>30 actividades de campo</div></div>"
        f"<div class='cyber-badge'>{conteos['MP']}</div>"
        "</div>"
        "<div class='cyber-card'>"
        "<div><div style='font-weight:600;color:#fbbf24;'>0. PARA REVISAR</div><div style='font-size:12px;color:#94a3b8;'>Sin coincidencia / Sin cuota</div></div>"
        f"<div class='cyber-badge cyber-badge-warn'>{conteos['REVISAR']}</div>"
        "</div>"
        "</div>"
        "</div>"
        "<div class='cyber-stats'>"
        f"<div class='cyber-stat-box'><div style='font-size:11px;color:#94a3b8;'>CLASIFICADOS</div><div style='font-size:20px;font-weight:700;color:#38bdf8;'>{procesados}</div></div>"
        f"<div class='cyber-stat-box'><div style='font-size:11px;color:#94a3b8;'>PENDIENTES IA</div><div style='font-size:20px;font-weight:700;color:#f8fafc;'>{pendientes}</div></div>"
        f"<div class='cyber-stat-box'><div style='font-size:11px;color:#94a3b8;'>AVANCE LOTE</div><div style='font-size:20px;font-weight:700;color:#10b981;'>{pct}%</div></div>"
        "</div>"
        "<div class='cyber-bar-bg'><div class='cyber-bar-fill'></div></div>"
        "</div>"
    )
    return html


def procesar_carpeta(carpeta_objetivo, lista_claves, hilos=4, rellenar_vacias=True):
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

    carpeta_formatos_mp = os.path.join(carpeta_objetivo, "2. FORMATOS MP")
    for doc_o_vid in archivos_directos_mp:
        mover_sin_sobrescribir(doc_o_vid, carpeta_formatos_mp)

    conteos = {
        "F17": 0,
        "MP_DOC": len(archivos_directos_mp),
        "MP": 0,
        "REVISAR": 0
    }

    prompt = construir_prompt()
    carpeta_revisar = os.path.join(carpeta_objetivo, "0. PARA REVISAR")
    registros = []
    total_fotos = len(fotos)
    gestor_keys = GestorClavesAPI(lista_claves)

    # Ajuste inteligente de concurrencia según cantidad de API Keys para evitar error 429
    hilos_efectivos = 1 if len(lista_claves) == 1 else min(hilos, len(lista_claves) * 2)

    panel_placeholder = st.empty()
    panel_placeholder.markdown(
        renderizar_panel_futurista(total_fotos, len(archivos_directos_mp), 0, conteos, activo=True),
        unsafe_allow_html=True
    )

    if total_fotos > 0:
        completadas = 0
        with ThreadPoolExecutor(max_workers=hilos_efectivos) as executor:
            futuros = {executor.submit(clasificar_con_gemini, f, prompt, gestor_keys): f for f in fotos}
            for futuro in as_completed(futuros):
                ruta_foto, ruta_ia, analisis, info_modelo = futuro.result()
                nombre = os.path.basename(ruta_foto)
                completadas += 1

                if ruta_ia in ("SIN_CUOTA", "SATURADO"):
                    mover_sin_sobrescribir(ruta_foto, carpeta_revisar)
                    conteos["REVISAR"] += 1
                    registros.append({
                        "Archivo": nombre,
                        "Destino": "0. PARA REVISAR (Sin cuota)",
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
                        conteos["F17"] += 1
                    elif relativa.startswith("2. FORMATOS MP"):
                        conteos["MP_DOC"] += 1
                    elif relativa.startswith("3. MANTENIMIENTO"):
                        conteos["MP"] += 1
                    else:
                        conteos["REVISAR"] += 1

                if len(lista_claves) == 1 and completadas < total_fotos:
                    time.sleep(3.5)

                panel_placeholder.markdown(
                    renderizar_panel_futurista(total_fotos, len(archivos_directos_mp), completadas, conteos, activo=True),
                    unsafe_allow_html=True
                )

    if rellenar_vacias:
        rellenar_carpetas_vacias(carpeta_objetivo, todas_subcarpetas)

    panel_placeholder.markdown(
        renderizar_panel_futurista(total_fotos, len(archivos_directos_mp), total_fotos, conteos, activo=False),
        unsafe_allow_html=True
    )

    return registros, len(archivos_directos_mp)


# --- INTERFAZ WEB ---
st.title("📡 Ordenador Automático de Inspección Telecom")

with st.container(border=True):
    st.subheader("🔑 Paso 1: Ingresa una o varias Gemini API Keys")
    col_key, col_btn = st.columns([4, 1])
    with col_key:
        api_keys_raw = st.text_area(
            "Pega aquí tus claves de Google AI Studio (una por línea o separadas por coma):",
            value=os.getenv("GEMINI_API_KEY", ""),
            height=95,
            placeholder="AIzaSyClave1...\nAIzaSyClave2...\nAIzaSyClave3...",
            help="Si pegas varias claves, el sistema saltará automáticamente a la siguiente cuando se agoten los tokens o cuota de una clave."
        )
    with col_btn:
        st.write("")
        st.write("")
        verificar_btn = st.button("🔍 Verificar Claves", use_container_width=True)

    claves_detectadas = parsear_api_keys(api_keys_raw)
    if claves_detectadas:
        st.caption(f"Claves cargadas en rotación: **{len(claves_detectadas)}** clave(s) | Resolución IA: **768×768 px** (Alta nitidez sin gasto extra)")

    if verificar_btn:
        if not claves_detectadas:
            st.warning("Pega al menos una API Key en el recuadro antes de verificar.")
        else:
            for idx, k in enumerate(claves_detectadas, start=1):
                with st.spinner(f"Verificando Clave #{idx}..."):
                    ok, msg = probar_api_key(k)
                    if ok:
                        st.success(f"**Clave #{idx}** ({k[:8]}...): {msg}")
                    else:
                        st.error(f"**Clave #{idx}** ({k[:8]}...): {msg}")

with st.sidebar:
    st.header("Ajustes del Lote")
    hilos_paralelos = st.slider(
        "Velocidad máxima (Hilos simultáneos)",
        min_value=1,
        max_value=8,
        value=4,
        help="Con 1 clave se ajusta automáticamente a 1 hilo seguro para evitar bloqueo por minuto; con 2+ claves trabaja en paralelo."
    )
    rellenar_no_aplica = st.checkbox("Rellenar carpetas vacías con 'NO APLICA.jpg'", value=True)
    st.caption(f"Soporte HEIC (iPhone): {'✅ Activo' if SOPORTE_HEIC else '⚠️ No instalado'}")

st.subheader("📂 Paso 2: Selecciona cómo deseas ordenar")
tab_nube, tab_local = st.tabs([
    "☁️ Modo Subir Archivos / ZIP (Hasta 10 GB)",
    "💻 Modo Carpeta Local (PC - Sin límite de GB)"
])

with tab_nube:
    st.markdown("Sube un archivo **.ZIP** con el nombre de la estación (ej. `1. Palmeras Mantenimiento.zip`) o fotos/videos/PDF/Excel sueltos.")
    nombre_estacion_nube = st.text_input(
        "Nombre de la Estación / Site (Opcional - si lo dejas vacío toma el nombre del archivo ZIP):",
        placeholder="Ej: 1. Palmeras Mantenimiento"
    )
    archivos_subidos = st.file_uploader(
        "Selecciona archivos o paquetes ZIP",
        accept_multiple_files=True,
        type=[
            "zip", "jpg", "jpeg", "png", "webp", "bmp", "heic",
            "mp4", "mov", "avi", "mkv", "wmv", "3gp",
            "pdf", "xlsx", "xls", "xlsm", "csv", "doc", "docx"
        ]
    )
    if st.button("🚀 Clasificar y Generar ZIP", type="primary"):
        if not claves_detectadas:
            st.error("Ingresa al menos una Gemini API Key en el Paso 1.")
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

            nombre_zip_final = f"{nombre_base_salida}_ORDENADO.zip"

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

            regs, n_directos = procesar_carpeta(tmp_dir, claves_detectadas, hilos_paralelos, rellenar_no_aplica)

            with st.spinner("Empaquetando carpetas finales sin saturar memoria..."):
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

            st.write(f"**Resumen:** {len(regs)} fotos analizadas | {n_directos} archivos (videos/PDF/Excel) enviados directo a `2. FORMATOS MP`")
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
    st.markdown("**Recomendado para 1,000 - 2,000 fotos:** Ordena directo en tu disco duro en pocos minutos.")
    ruta_local = st.text_input("Ruta de la carpeta con fotos:", placeholder=r"C:\Inspecciones\1. Palmeras Mantenimiento")
    if st.button("🚀 Ordenar Carpeta Local", type="primary"):
        if not claves_detectadas:
            st.error("Ingresa al menos una Gemini API Key en el Paso 1.")
        elif not ruta_local or not os.path.isdir(ruta_local):
            st.error("La ruta ingresada no existe o no es una carpeta válida.")
        else:
            regs, n_directos = procesar_carpeta(ruta_local, claves_detectadas, hilos_paralelos, rellenar_no_aplica)
            st.write(f"**Resumen:** {len(regs)} fotos analizadas | {n_directos} archivos (videos/PDF/Excel) enviados directo a `2. FORMATOS MP`")
            if regs:
                st.dataframe(regs, use_container_width=True)

import tkinter as tk
from tkinter import ttk
import os
import sys
import re
import gzip
import socket
import time
import threading
import json
import urllib.request
import urllib.parse
import webbrowser
import ctypes
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed


if "__compiled__" in globals() or getattr(sys, "frozen", False):
    ruta_exe_real = (
        os.environ.get("NUITKA_ONEFILE_BINARY")
        or sys.argv[0]
        or sys.executable
    )
    CARPETA_BASE = os.path.dirname(os.path.abspath(ruta_exe_real))
else:
    CARPETA_BASE = os.path.dirname(os.path.abspath(__file__))

RUTA_CACHE = os.path.join(CARPETA_BASE, "servers_cache.json")
RUTA_FAVORITOS = os.path.join(CARPETA_BASE, "servers_favorites.json")
RUTA_CONFIG = os.path.join(CARPETA_BASE, "launcher_config.json")
HOST_CODSERVERS = "codservers.pages" + ".dev"
URL_API_PLUTONIUM = f"https://{HOST_CODSERVERS}/plutonium-api/"
URL_API_MASTER = f"https://{HOST_CODSERVERS}/master-api/"
PRIMERA_EJECUCION = not os.path.exists(RUTA_CACHE)

aviso_primera_ejecucion = None

MAPAS = {
    "mp_la": "Aftermath",
    "mp_dockside": "Cargo",
    "mp_carrier": "Carrier",
    "mp_drone": "Drone",
    "mp_express": "Express",
    "mp_hijacked": "Hijacked",
    "mp_meltdown": "Meltdown",
    "mp_overflow": "Overflow",
    "mp_nightclub": "Plaza",
    "mp_raid": "Raid",
    "mp_slums": "Slums",
    "mp_village": "Standoff",
    "mp_turbine": "Turbine",
    "mp_socotra": "Yemen",
    "mp_nuketown_2020": "Nuketown 2025",
    "mp_downhill": "Downhill",
    "mp_mirage": "Mirage",
    "mp_hydro": "Hydro",
    "mp_skate": "Grind",
    "mp_concert": "Encore",
    "mp_magma": "Magma",
    "mp_vertigo": "Vertigo",
    "mp_studio": "Studio",
    "mp_uplink": "Uplink",
    "mp_bridge": "Detour",
    "mp_castaway": "Cove",
    "mp_paintball": "Rush",
    "mp_dig": "Dig",
    "mp_frostbite": "Frost",
    "mp_pod": "Pod",
    "mp_takeoff": "Takeoff",
    "zm_transit": "TranZit",
    "zm_nuked": "Nuketown Zombies",
    "zm_highrise": "Die Rise",
    "zm_prison": "Mob of the Dead",
    "zm_buried": "Buried",
    "zm_tomb": "Origins"
}
MODOS = {
    "tdm": "Team Deathmatch",
    "dm": "Free-For-All",
    "dom": "Domination",
    "sd": "Search & Destroy",
    "ctf": "Capture the Flag",
    "hq": "Headquarters",
    "dem": "Demolition",
    "kc": "Kill Confirmed",
    "koth": "Hardpoint",
    "conf": "Kill Confirmed",
    "oic": "One in the Chamber",
    "sas": "Sticks and Stones",
    "gun": "Gun Game",
    "shrp": "Sharpshooter",
    "zclassic": "Classic",
    "zstandard": "Survival",
    "zgrief": "Grief"
}

tarjetas_activas = {}
tarjeta_expandida_key = None
datos_plutonium_cache = {}
datos_master_cache = {}

orden_actual_tabs = {"t6mp": [], "t6zm": []}
limite_visible_tabs = {"t6mp": 45, "t6zm": 45}
ultimo_scroll_ts = 0.0

servidores_descubiertos = []
ultimos_resultados = []
favoritos = set()
canvases = {}

lock_servidores = threading.Lock()
lock_estado_api = threading.Lock()
lock_estado_udp = threading.Lock()
lock_estado_plutonium = threading.Lock()
lock_ping_cache = threading.Lock()


buscando_en_api = False
actualizando_udp = False
buscando_plutonium = False
ultimo_fetch_api = 0.0
ultimo_fetch_plutonium = 0.0



ocultar_vacios_var = None
ordenar_por_ping_var = None
max_ping_var = None
estado_ping_cache = {}


busqueda_var = None
solo_favoritos = False
entrada_busqueda = None
boton_favoritos = None
insignia_favoritos = None
texto_insignia_favoritos = None
botones_pestanas = {}
notebook = None
tab_mp = None
tab_zm = None


def crear_pestanas_limpias(padre, color_fondo, paginas, padx_barra=0, pady_barra=(0, 0)):
    contenedor = tk.Frame(padre, bg=color_fondo, bd=0, highlightthickness=0)
    barra = tk.Frame(contenedor, bg=color_fondo, bd=0, highlightthickness=0)
    barra.pack(fill="x", padx=padx_barra, pady=pady_barra)

    cuerpo = tk.Frame(contenedor, bg=color_fondo, bd=0, highlightthickness=0)
    cuerpo.pack(fill="both", expand=True)

    botones = []
    frames = []

    def seleccionar(indice):
        for i, (btn, frm) in enumerate(zip(botones, frames)):
            if i == indice:
                btn.config(bg="#0078d7", fg="#ffffff", activebackground="#0078d7")
                frm.pack(fill="both", expand=True)
            else:
                btn.config(bg="#1d1d1d", fg="#bbbbbb", activebackground="#252525")
                frm.pack_forget()

    for idx, (titulo, crear_contenido) in enumerate(paginas):
        frm = tk.Frame(cuerpo, bg=color_fondo, bd=0, highlightthickness=0)
        crear_contenido(frm)
        frames.append(frm)

        btn = tk.Button(
            barra,
            text=titulo,
            font=("Segoe UI", 8, "bold"),
            bg="#1d1d1d",
            fg="#bbbbbb",
            activebackground="#252525",
            activeforeground="#ffffff",
            bd=0,
            highlightthickness=0,
            takefocus=False,
            padx=14,
            pady=5,
            cursor="hand2",
            command=lambda i=idx: seleccionar(i)
        )
        btn.pack(side="left", padx=(0, 2))
        botones.append(btn)

    if botones:
        seleccionar(0)

    return contenedor






def cargar_favoritos():
    try:
        if os.path.exists(RUTA_FAVORITOS):
            with open(RUTA_FAVORITOS, "r", encoding="utf-8") as archivo:
                datos = json.load(archivo)
            if isinstance(datos, list):
                return {str(item) for item in datos if item}
    except Exception:
        pass
    return set()


def guardar_favoritos():
    temporal = RUTA_FAVORITOS + ".tmp"
    try:
        with open(temporal, "w", encoding="utf-8") as archivo:
            json.dump(sorted(favoritos), archivo, ensure_ascii=False)
        os.replace(temporal, RUTA_FAVORITOS)
    except Exception:
        try:
            if os.path.exists(temporal):
                os.remove(temporal)
        except Exception:
            pass


def cargar_config():
    config_por_defecto = {
        "solo_favoritos": False,
        "ocultar_vacios": True,
        "ordenar_por_ping": False,
        "max_ping": "All"
    }
    try:
        if os.path.exists(RUTA_CONFIG):
            with open(RUTA_CONFIG, "r", encoding="utf-8") as archivo:
                datos = json.load(archivo)
            if isinstance(datos, dict):
                config_por_defecto["solo_favoritos"] = bool(
                    datos.get("solo_favoritos", False)
                )
                config_por_defecto["ocultar_vacios"] = bool(
                    datos.get("ocultar_vacios", True)
                )
                config_por_defecto["ordenar_por_ping"] = bool(
                    datos.get("ordenar_por_ping", False)
                )
                mp = str(datos.get("max_ping", "All"))
                if mp in ("All", "< 80 ms", "< 120 ms", "< 180 ms"):
                    config_por_defecto["max_ping"] = mp
    except Exception:
        pass
    return config_por_defecto


def guardar_config():
    temporal = RUTA_CONFIG + ".tmp"
    datos = {
        "solo_favoritos": bool(solo_favoritos),
        "ocultar_vacios": (
            bool(ocultar_vacios_var.get())
            if ocultar_vacios_var is not None
            else True
        ),
        "ordenar_por_ping": (
            bool(ordenar_por_ping_var.get())
            if ordenar_por_ping_var is not None
            else False
        ),
        "max_ping": (
            str(max_ping_var.get())
            if max_ping_var is not None
            else "All"
        )
    }
    try:
        with open(temporal, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, ensure_ascii=False)
        os.replace(temporal, RUTA_CONFIG)
    except Exception:
        try:
            if os.path.exists(temporal):
                os.remove(temporal)
        except Exception:
            pass



favoritos = cargar_favoritos()
config_inicial = cargar_config()
solo_favoritos = config_inicial["solo_favoritos"]


def cargar_cache_disco():
    try:
        if os.path.exists(RUTA_CACHE):
            with open(RUTA_CACHE, "r", encoding="utf-8") as archivo:
                datos = json.load(archivo)

            if isinstance(datos, list):
                return [
                    servidor for servidor in datos
                    if isinstance(servidor, dict)
                    and servidor.get("key")
                    and servidor.get("ip")
                    and servidor.get("port")
                    and servidor.get("modo_juego") in ("t6mp", "t6zm")
                    and str(servidor.get("game_id", "")).upper()
                    in ("T6", "T6ZM")
                ]
    except Exception:
        pass

    return []


def guardar_cache_disco(lista):
    temporal = RUTA_CACHE + ".tmp"
    try:
        with open(temporal, "w", encoding="utf-8") as archivo:
            json.dump(lista, archivo, ensure_ascii=False)
        os.replace(temporal, RUTA_CACHE)
    except Exception:
        try:
            if os.path.exists(temporal):
                os.remove(temporal)
        except Exception:
            pass


servidores_descubiertos = cargar_cache_disco()


def limpiar_colores(texto):
    return re.sub(r"\^[0-9a-zA-Z]", "", str(texto)).strip()


def tiene_colores_cod(texto):
    return bool(re.search(r"\^[0-9]", str(texto)))


def normalizar_nombre_cod(texto):
    texto = str(texto)
    texto = texto.replace("&#94;", "^").replace("&amp;", "&")
    texto = re.sub(r"\\+x(?:5e|5E)|\\+u(?:005e|005E)", "^", texto)
    return texto.strip()


COLORES_COD = {
    "0": "#888888",
    "1": "#ff0000",
    "2": "#00ff00",
    "3": "#ffff00",
    "4": "#0000ff",
    "5": "#00ffff",
    "6": "#ff00ff",
    "7": "#ffffff",
    "8": "#ff7f00",
    "9": "#7f7f7f"
}


def actualizar_nombre_cod(widget, texto):
    texto = normalizar_nombre_cod(texto)
    widget.configure(state="normal")
    widget.delete("1.0", "end")

    color_actual = "7"
    posicion = 0

    while posicion < len(texto):
        if texto[posicion] == "^" and posicion + 1 < len(texto):
            siguiente = texto[posicion + 1]

            if siguiente == "^":
                widget.insert("end", "^", f"cod_{color_actual}")
                posicion += 2
                continue

            if siguiente in COLORES_COD:
                color_actual = siguiente
                posicion += 2
                continue

        siguiente_marca = texto.find("^", posicion)
        if siguiente_marca == -1:
            siguiente_marca = len(texto)

        if siguiente_marca == posicion:
            widget.insert(
                "end",
                texto[posicion],
                f"cod_{color_actual}"
            )
            posicion += 1
            continue

        widget.insert(
            "end",
            texto[posicion:siguiente_marca],
            f"cod_{color_actual}"
        )
        posicion = siguiente_marca

    widget.configure(state="disabled")


def texto_busqueda_normalizado(texto):
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(
        caracter for caracter in texto
        if not unicodedata.combining(caracter)
    )
    return texto.casefold().strip()


def enviar_texto_a_consola_externa(hwnd, texto):
    user32 = ctypes.windll.user32
    WM_CHAR = 0x0102
    WM_KEYDOWN = 0x0100
    WM_KEYUP = 0x0101

    for caracter in texto:
        user32.PostMessageW(hwnd, WM_CHAR, ord(caracter), 0)
        time.sleep(0.01)

    user32.PostMessageW(hwnd, WM_KEYDOWN, 0x0D, 0x001C0001)
    time.sleep(0.02)
    user32.PostMessageW(hwnd, WM_KEYUP, 0x0D, 0xC01C0001)


def buscar_ventanas_plutonium():
    user32 = ctypes.windll.user32
    hwnd_juego = None
    hwnd_consola = None

    def enum_callback(hwnd, _):
        nonlocal hwnd_juego, hwnd_consola
        largo = user32.GetWindowTextLengthW(hwnd)

        if largo > 0:
            buf = ctypes.create_unicode_buffer(largo + 1)
            user32.GetWindowTextW(hwnd, buf, largo + 1)
            titulo = buf.value.lower()

            clase_buf = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(hwnd, clase_buf, 64)
            clase = clase_buf.value

            if "plutonium t6" in titulo or "black ops ii" in titulo:
                hwnd_juego = hwnd
            elif clase == "ConsoleWindowClass" and (
                "plutonium" in titulo or "t6" in titulo
            ):
                hwnd_consola = hwnd

        return True

    wnd_enum_proc = ctypes.WINFUNCTYPE(
        ctypes.c_bool,
        ctypes.c_void_p,
        ctypes.c_void_p
    )
    user32.EnumWindows(wnd_enum_proc(enum_callback), 0)
    return hwnd_juego, hwnd_consola


def lanzar_plutonium(modo_juego):
    try:
        os.startfile(f"plutonium://play/{modo_juego}/")
    except Exception:
        pass


def conectar_automaticamente(datos_srv):
    comando_connect = f"connect {datos_srv['ip']}:{datos_srv['port']}"
    hwnd_juego, hwnd_consola = buscar_ventanas_plutonium()

    if hwnd_juego or hwnd_consola:
        if hwnd_consola:
            enviar_texto_a_consola_externa(hwnd_consola, "disconnect")
            time.sleep(1.3)
            enviar_texto_a_consola_externa(hwnd_consola, comando_connect)
        return

    root.after(0, lambda: lanzar_plutonium(datos_srv["modo_juego"]))

    for _ in range(40):
        time.sleep(0.5)
        hwnd_juego, hwnd_consola = buscar_ventanas_plutonium()

        if hwnd_juego and hwnd_consola:
            time.sleep(5.5)
            enviar_texto_a_consola_externa(hwnd_consola, comando_connect)
            return


def conectar_servidor(datos_srv, boton):
    temporizador_anterior = getattr(boton, "_temporizador_reset", None)
    if temporizador_anterior is not None:
        try:
            root.after_cancel(temporizador_anterior)
        except tk.TclError:
            pass

    boton.config(text="Connecting...", bg="#2e7d32", activebackground="#388e3c")
    root.update_idletasks()

    threading.Thread(
        target=conectar_automaticamente,
        args=(dict(datos_srv),),
        daemon=True
    ).start()

    def restaurar_boton():
        try:
            if boton.winfo_exists():
                boton.config(
                    text="JOIN",
                    bg="#0078d7",
                    activebackground="#198ae6"
                )
                boton._temporizador_reset = None
        except tk.TclError:
            pass


    boton._temporizador_reset = root.after(2500, restaurar_boton)


def descargar_json_curl_paralelo(url, timeout_seg=5):
    url_limpia = "".join(url.split())
    solicitud = urllib.request.Request(
        url_limpia,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json",
            "Accept-Encoding": "gzip"
        }
    )

    with urllib.request.urlopen(solicitud, timeout=float(timeout_seg)) as respuesta:
        contenido = respuesta.read()

        if (
            respuesta.headers.get("Content-Encoding") == "gzip"
            or contenido[:2] == b"\x1f\x8b"
        ):
            contenido = gzip.decompress(contenido)

        return json.loads(contenido.decode("utf-8", errors="ignore"))


def extraer_coincidencia_gameservers(servidor, busqueda_limpia=None):
    if not isinstance(servidor, dict):
        return None

    juego = servidor.get("game", {})
    if isinstance(juego, dict):
        id_juego = str(juego.get("id", "")).strip().upper()
    else:
        id_juego = str(juego).strip().upper()

    if id_juego == "T6":
        modo_juego = "t6mp"
    elif id_juego == "T6ZM":
        modo_juego = "t6zm"
    else:
        return None

    nombre = normalizar_nombre_cod(
        servidor.get("name") or servidor.get("hostname") or ""
    )
    ip = str(servidor.get("ip", "")).strip()

    try:
        puerto = int(servidor.get("port", 0))
    except (TypeError, ValueError):
        puerto = 0

    direccion = str(servidor.get("address", ""))
    if (not ip or not puerto) and ":" in direccion:
        partes = direccion.rsplit(":", 1)
        ip = partes[0].strip()
        try:
            puerto = int(partes[1].strip())
        except (IndexError, TypeError, ValueError):
            puerto = 0

    if not ip or puerto <= 0:
        return None

    mapa_obj = servidor.get("map", {})
    mapa_raw = (
        str(mapa_obj.get("display") or mapa_obj.get("raw") or "")
        if isinstance(mapa_obj, dict)
        else str(mapa_obj)
    ).strip()

    modo_obj = servidor.get("mode", {})
    modo_raw = (
        str(modo_obj.get("display") or modo_obj.get("raw") or "")
        if isinstance(modo_obj, dict)
        else str(modo_obj)
    ).strip()

    jugadores_obj = servidor.get("players", {})
    try:
        if isinstance(jugadores_obj, dict):
            jugadores = int(jugadores_obj.get("current", 0))
            max_jugadores = str(jugadores_obj.get("max", 18))
        else:
            jugadores = int(jugadores_obj or 0)
            max_jugadores = "18"
    except (TypeError, ValueError):
        jugadores = 0
        max_jugadores = "18"

    loc_obj = servidor.get("location") or {}
    if isinstance(loc_obj, dict):
        pais_nombre = str(
            loc_obj.get("countryName") or loc_obj.get("countryCode") or "Unknown"
        ).strip()
        ciudad_nombre = str(loc_obj.get("cityName") or "").strip()
        if ciudad_nombre and pais_nombre != "Unknown":
            pais_completo = f"{pais_nombre} ({ciudad_nombre})"
        else:
            pais_completo = pais_nombre or "Unknown"
    else:
        pais_completo = "Unknown"

    webfront_directo = str(
        servidor.get("webfront_url")
        or servidor.get("webfrontUrl")
        or servidor.get("webfront")
        or ""
    ).strip()

    return {
        "key": f"{ip}:{puerto}",
        "ip": ip,
        "port": puerto,
        "nombre": nombre or f"{ip}:{puerto}",
        "modo_juego": modo_juego,
        "game_id": id_juego,
        "mapa_api": MAPAS.get(mapa_raw, mapa_raw or "Unknown"),
        "modo_api": MODOS.get(modo_raw.lower(), modo_raw or "Unknown"),
        "jug_api": jugadores,
        "max_api": max_jugadores,
        "pais_api": pais_completo,
        "webfront_api": webfront_directo
    }



def obtener_datos_desde_plutonium():
    host_pluto = "plutonium" + ".pw"
    host_render = "pluservers.onrender" + ".com"
    urls_intento = [
        URL_API_PLUTONIUM,
        f"https://{host_render}/api/servers",
        f"https://{host_pluto}/api/servers"
    ]
    servidores = None
    for url in urls_intento:
        try:
            resp = descargar_json_curl_paralelo(url, timeout_seg=12)
            if isinstance(resp, list) and len(resp) > 0:
                servidores = resp
                break
        except Exception:
            continue

    if not isinstance(servidores, list):
        raise ValueError("Respuesta inválida de la API de Plutonium")



    datos = {}
    for servidor in servidores:
        if not isinstance(servidor, dict):
            continue

        juego = str(servidor.get("game", "")).strip().lower()
        if juego not in ("t6mp", "t6zm"):
            continue

        ip = str(servidor.get("ip", "")).strip()
        try:
            puerto = int(servidor.get("port", 0))
        except (TypeError, ValueError):
            continue

        if not ip or puerto <= 0:
            continue

        nombre = normalizar_nombre_cod(servidor.get("hostname") or "")
        jugadores_raw = servidor.get("players")
        lista_jugadores = []
        if isinstance(jugadores_raw, list):
            for jug in jugadores_raw:
                if not isinstance(jug, dict):
                    continue
                user = limpiar_colores(
                    normalizar_nombre_cod(jug.get("username") or "Player")
                ) or "Player"
                try:
                    ping_j = (
                        int(jug.get("ping"))
                        if jug.get("ping") is not None
                        else None
                    )
                except (TypeError, ValueError):
                    ping_j = None
                lista_jugadores.append((user, ping_j))

        lista_jugadores.sort(key=lambda x: x[1] if x[1] is not None else 9999)
        datos[f"{ip}:{puerto}"] = {
            "nombre": nombre,
            "jugadores": lista_jugadores
        }

    return datos


def obtener_webfronts_desde_master():
    try:
        data = descargar_json_curl_paralelo(URL_API_MASTER, timeout_seg=10)
    except Exception:
        return {}

    if isinstance(data, list):
        instancias = data
    elif isinstance(data, dict):
        instancias = (
            data.get("instances")
            or (
                data.get("data", {}).get("instances")
                if isinstance(data.get("data"), dict)
                else []
            )
            or []
        )
    else:
        return {}

    por_clave = {}
    candidatos_por_ip = {}

    for inst in instancias:
        if not isinstance(inst, dict):
            continue
        wf_inst = str(
            inst.get("webfront_url")
            or inst.get("webfrontUrl")
            or inst.get("webfront")
            or ""
        ).strip()
        ip_inst = str(
            inst.get("ip_address") or inst.get("ipAddress") or ""
        ).strip()

        srvs = inst.get("servers")
        if not isinstance(srvs, list):
            continue

        for srv in srvs:
            if not isinstance(srv, dict):
                continue
            try:
                puerto = int(srv.get("port", 0))
            except (TypeError, ValueError):
                continue
            if puerto <= 0:
                continue

            wf_srv = str(
                srv.get("webfront_url")
                or srv.get("webfrontUrl")
                or srv.get("webfront")
                or srv.get("url")
                or wf_inst
            ).strip()

            ips = {
                str(x).strip()
                for x in (
                    srv.get("resolved_external_ip_address"),
                    srv.get("ip"),
                    ip_inst
                )
                if x and str(x).strip()
            }
            for ip in ips:
                por_clave[f"{ip}:{puerto}"] = wf_srv
                candidatos_por_ip.setdefault(ip, set()).add(wf_srv)

    for ip, urls in candidatos_por_ip.items():
        if len(urls) == 1:
            unica = next(iter(urls))
            if unica:
                por_clave[f"ip:{ip}"] = unica

    return por_clave



def obtener_ping_guardado(key):
    with lock_ping_cache:
        return estado_ping_cache.get(key)


def color_para_ping(ping):
    try:
        ping = max(0, int(ping))
    except (TypeError, ValueError):
        return "#888888"

    if ping <= 50:
        return "#4caf50"

    if ping <= 170:
        inicio, fin = (76, 175, 80), (255, 179, 0)
        porcentaje = (ping - 50) / 120
    else:
        inicio, fin = (255, 179, 0), (244, 67, 54)
        porcentaje = min(1.0, (ping - 170) / 130)

    rgb = tuple(
        round(a + (b - a) * porcentaje)
        for a, b in zip(inicio, fin)
    )
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def color_para_ocupacion(jugadores, max_jugadores):
    try:
        capacidad = int(max_jugadores)
        actual = int(jugadores)
    except (TypeError, ValueError):
        return "#6b7280"

    if capacidad <= 0 or actual <= 0:
        return "#6b7280"

    ocupacion = max(0.0, min(1.0, actual / capacidad))
    verde = (34, 197, 94)
    amarillo = (234, 179, 8)
    rojo = (239, 68, 68)

    if ocupacion <= 0.5:
        inicio, fin = verde, amarillo
        progreso = ocupacion / 0.5
    else:
        inicio, fin = amarillo, rojo
        progreso = (ocupacion - 0.5) / 0.5

    rgb = tuple(
        round(a + (b - a) * progreso)
        for a, b in zip(inicio, fin)
    )
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def dibujar_barra_jugadores(canvas, jugadores, max_jugadores, color_barra):
    canvas.delete("all")
    ancho, alto = 30, 5


    canvas.create_rectangle(0, 0, ancho, alto, fill="#2b2b2e", outline="")

    try:
        actual = max(0, int(jugadores))
        capacidad = int(max_jugadores)
    except (TypeError, ValueError):
        return

    if capacidad <= 0 or actual <= 0:
        return

    llenado = min(ancho, round((actual / capacidad) * ancho))
    if llenado > 0:
        canvas.create_rectangle(0, 0, llenado, alto, fill=color_barra, outline="")



def convertir_cache_a_resultados(lista):
    resultados = []

    for servidor in lista:
        try:
            if servidor.get("modo_juego") not in ("t6mp", "t6zm"):
                continue

            ping_guardado = obtener_ping_guardado(servidor["key"])
            if ping_guardado:
                ping_txt, color_ping = ping_guardado
            else:
                ping_txt, color_ping = "N/A", "#888888"

            resultados.append({
                "key": servidor["key"],
                "ip": servidor["ip"],
                "port": servidor["port"],
                "nombre": normalizar_nombre_cod(servidor["nombre"]),
                "modo_juego": servidor["modo_juego"],
                "mapa": servidor.get("mapa_api", "Unknown"),
                "modo": servidor.get("modo_api", "Unknown"),
                "jugadores": servidor.get("jug_api", 0),
                "max_jug": servidor.get("max_api", "18"),
                "ping_txt": ping_txt,
                "color_ping": color_ping,
                "pais": servidor.get("pais_api", "Unknown"),
                "webfront": (
                    datos_master_cache.get(servidor["key"])
                    or datos_master_cache.get(f"ip:{servidor['ip']}")
                    or servidor.get("webfront_api", "")
                ),
                "lista_jugadores": (
                    datos_plutonium_cache.get(servidor["key"], {}).get(
                        "jugadores", []
                    )
                )
            })

        except (KeyError, TypeError):
            continue

    return resultados


def agregar_descubiertos_y_pintar(nuevos_items):
    global servidores_descubiertos
    if not nuevos_items:
        return

    with lock_servidores:
        existentes = {
            servidor["key"]: servidor
            for servidor in servidores_descubiertos
            if (
                isinstance(servidor, dict)
                and servidor.get("key")
                and servidor.get("modo_juego") in ("t6mp", "t6zm")
            )
        }

        for item in nuevos_items:
            if item.get("modo_juego") in ("t6mp", "t6zm"):
                existentes[item["key"]] = item

        servidores_descubiertos = list(existentes.values())
        copia_completa = list(servidores_descubiertos)
        guardar_cache_disco(copia_completa)

    resultados_api = convertir_cache_a_resultados(copia_completa)
    root.after(0, lambda datos=resultados_api: sincronizar_interfaz(datos))
    threading.Thread(target=actualizar_estado_udp, daemon=True).start()


def descargar_desde_gameservers_paralelo():
    global servidores_descubiertos

    marca_tiempo = int(time.time() * 1000)
    host = "gameserve" + ".rs"
    ruta = "/" + "/".join(["api", "v1", "servers"])
    limite = 500
    offset = 0
    paginas_por_lote = 8
    encontrados_totales = {}
    barrido_completo = False

    def descargar_pagina(offset_pagina):
        parametros = urllib.parse.urlencode({
            "limit": limite,
            "offset": offset_pagina,
            "t": marca_tiempo
        })
        url = f"https://{host}{ruta}?{parametros}"
        respuesta = descargar_json_curl_paralelo(url, timeout_seg=8)

        if not isinstance(respuesta, dict):
            raise ValueError("Respuesta inválida de GameServers")

        bloque = respuesta.get("data", {})
        servidores = bloque.get("servers", []) if isinstance(bloque, dict) else []
        if not isinstance(servidores, list):
            raise ValueError("Lista de servidores inválida")

        paginacion = respuesta.get("pagination", {})
        if not isinstance(paginacion, dict):
            paginacion = {}

        hay_mas = paginacion.get("hasMore")
        pagina_final = (
            hay_mas is False
            or (hay_mas is not True and len(servidores) < limite)
        )
        return servidores, pagina_final

    with ThreadPoolExecutor(max_workers=paginas_por_lote) as executor:
        while True:
            offsets = [
                offset + indice * limite
                for indice in range(paginas_por_lote)
            ]
            tareas = {
                executor.submit(descargar_pagina, offset_pagina): offset_pagina
                for offset_pagina in offsets
            }
            paginas = {}
            errores = set()

            for tarea in as_completed(tareas):
                offset_pagina = tareas[tarea]
                try:
                    paginas[offset_pagina] = tarea.result()
                except Exception:
                    errores.add(offset_pagina)

            paginas_finales = [
                offset_pagina
                for offset_pagina, (_, pagina_final) in paginas.items()
                if pagina_final
            ]
            if paginas_finales:
                ultimo_offset = min(paginas_finales)
                offsets_a_procesar = [
                    offset_pagina
                    for offset_pagina in offsets
                    if offset_pagina <= ultimo_offset
                ]
                if any(offset_pagina in errores for offset_pagina in offsets_a_procesar):
                    break
                barrido_completo = True
            else:
                if errores:
                    break
                offsets_a_procesar = offsets

            for offset_pagina in offsets_a_procesar:
                servidores, _ = paginas[offset_pagina]
                for servidor in servidores:
                    item = extraer_coincidencia_gameservers(servidor)
                    if item:
                        encontrados_totales[item["key"]] = item

            if barrido_completo:
                break

            offset += paginas_por_lote * limite

    if not barrido_completo:
        return

    global datos_master_cache
    lista_limpia = list(encontrados_totales.values())
    if not datos_plutonium_cache:
        sincronizar_plutonium_en_cache()

    for servidor in lista_limpia:
        info_pluto = datos_plutonium_cache.get(servidor["key"])
        if info_pluto:
            nombre_pluto = info_pluto.get("nombre", "")
            if nombre_pluto and (
                tiene_colores_cod(nombre_pluto)
                or not tiene_colores_cod(servidor.get("nombre", ""))
            ):
                servidor["nombre"] = nombre_pluto


    try:
        wf_map = obtener_webfronts_desde_master()
        if wf_map:
            datos_master_cache = wf_map
        for servidor in lista_limpia:
            wf = (
                datos_master_cache.get(servidor["key"])
                or datos_master_cache.get(f"ip:{servidor['ip']}")
                or servidor.get("webfront_api", "")
            )
            if wf:
                servidor["webfront_api"] = wf
    except Exception:
        pass


    with lock_servidores:
        anteriores = {s["key"]: s for s in servidores_descubiertos}
        for srv in lista_limpia:
            prev = anteriores.get(srv["key"])
            if prev and prev.get("udp_ok"):
                srv["udp_ok"] = True
                srv["jug_api"] = prev.get("jug_api", srv["jug_api"])
                srv["mapa_api"] = prev.get("mapa_api", srv["mapa_api"])
                srv["modo_api"] = prev.get("modo_api", srv["modo_api"])
                srv["max_api"] = prev.get("max_api", srv["max_api"])
            elif srv["key"] in datos_plutonium_cache:
                jugs_pluto = datos_plutonium_cache[srv["key"]].get("jugadores")
                if isinstance(jugs_pluto, list):
                    srv["jug_api"] = len(jugs_pluto)
        servidores_descubiertos = lista_limpia
        guardar_cache_disco(lista_limpia)


    resultados_api = convertir_cache_a_resultados(lista_limpia)
    root.after(0, lambda datos=resultados_api: sincronizar_interfaz(datos))

    if lista_limpia:
        threading.Thread(target=actualizar_estado_udp, daemon=True).start()



def consultar_udp_directo(ip, puerto):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(1.2)

    try:
        try:
            inicio = time.perf_counter()
            sock.sendto(b"\xff\xff\xff\xffgetstatus\n", (ip, puerto))
            datos, _ = sock.recvfrom(8192)
            ping = max(1, int((time.perf_counter() - inicio) * 1000))
            lineas = datos.decode("latin-1", errors="ignore").split("\n")
            info = {}

            if len(lineas) > 1:
                partes = lineas[1].split("\\")
                for indice in range(1, len(partes) - 1, 2):
                    info[partes[indice].lower()] = partes[indice + 1]

            jugadores_reales = 0
            lista_jugadores = []
            for linea in lineas[2:]:
                linea_limpia = linea.strip()
                if not linea_limpia:
                    continue
                campos = linea_limpia.split(None, 2)
                if len(campos) >= 2 and campos[1] != "0":
                    jugadores_reales += 1
                    try:
                        ping_jug = int(campos[1])
                    except ValueError:
                        ping_jug = None
                    nombre_bruto = campos[2] if len(campos) >= 3 else ""
                    nombre_jug = (
                        limpiar_colores(normalizar_nombre_cod(nombre_bruto.strip('"')))
                        or f"Player {jugadores_reales}"
                    )
                    lista_jugadores.append((nombre_jug, ping_jug))

            lista_jugadores.sort(key=lambda x: x[1] if x[1] is not None else 9999)


            mapa_raw = info.get("mapname", "").strip()
            modo_raw = (
                info.get("g_gametype")
                or info.get("gametype")
                or ""
            ).strip()

            mapa = MAPAS.get(mapa_raw, mapa_raw) if mapa_raw else ""
            modo = (
                MODOS.get(modo_raw.lower(), modo_raw.upper())
                if modo_raw else ""
            )
            nombre = (
                info.get("sv_hostname")
                or info.get("hostname")
                or info.get("sv_name")
                or info.get("name")
                or info.get("server_name")
                or ""
            ).strip()
            nombre = normalizar_nombre_cod(nombre)

            return (
                ping,
                jugadores_reales,
                info.get("sv_maxclients", ""),
                mapa,
                modo,
                nombre,
                lista_jugadores
            )
        except (OSError, socket.timeout):
            pass

        try:
            inicio = time.perf_counter()
            sock.sendto(b"\xff\xff\xff\xffgetchallenge\n", (ip, puerto))
            datos, _ = sock.recvfrom(2048)
            if datos:
                ping = max(1, int((time.perf_counter() - inicio) * 1000))
                return ping, None, "", "", "", "", []
        except (OSError, socket.timeout):
            pass


        return None
    finally:
        sock.close()


def tarea_descubrir_en_segundo_plano():
    global buscando_en_api, ultimo_fetch_api

    with lock_estado_api:
        if buscando_en_api:
            return
        buscando_en_api = True

    try:
        descargar_desde_gameservers_paralelo()
    finally:
        with lock_estado_api:
            ultimo_fetch_api = time.time()
            buscando_en_api = False


def actualizar_estado_udp():
    global actualizando_udp

    with lock_estado_udp:
        if actualizando_udp:
            return
        actualizando_udp = True

    try:
        with lock_servidores:
            copia = list(servidores_descubiertos)

        if not copia:
            return

        copia.sort(
            key=lambda servidor: int(servidor.get("jug_api", 0) or 0),
            reverse=True
        )

        def procesar(servidor):
            key = servidor["key"]
            udp = consultar_udp_directo(servidor["ip"], servidor["port"])
            wf_actual = (
                datos_master_cache.get(key)
                or datos_master_cache.get(f"ip:{servidor['ip']}")
                or servidor.get("webfront_api", "")
            )
            jugadores_actuales = (
                datos_plutonium_cache.get(key, {}).get("jugadores", [])
            )

            if udp is not None:
                (
                    ping,
                    jugadores,
                    max_udp,
                    mapa_udp,
                    modo_udp,
                    nombre_udp,
                    lista_udp
                ) = udp
                ping_txt = f"{ping} ms"
                color_ping = color_para_ping(ping)

                nombre_api = normalizar_nombre_cod(
                    servidor.get("nombre", "")
                )
                nombre_udp = normalizar_nombre_cod(nombre_udp)
                if tiene_colores_cod(nombre_udp):
                    nombre = nombre_udp
                elif tiene_colores_cod(nombre_api):
                    nombre = nombre_api
                else:
                    nombre = nombre_udp or nombre_api

                if lista_udp:
                    jugadores_actuales = lista_udp

                if jugadores is not None:
                    jugadores_final = jugadores
                    servidor["udp_ok"] = True
                elif key in datos_plutonium_cache:
                    jugadores_final = len(jugadores_actuales)
                else:
                    jugadores_final = servidor.get("jug_api", 0)

                servidor["jug_api"] = jugadores_final
                if mapa_udp:
                    servidor["mapa_api"] = mapa_udp
                if modo_udp:
                    servidor["modo_api"] = modo_udp
                if max_udp:
                    servidor["max_api"] = max_udp

                with lock_ping_cache:
                    estado_ping_cache[key] = (ping_txt, color_ping)

                return {
                    "key": key,
                    "ip": servidor["ip"],
                    "port": servidor["port"],
                    "nombre": nombre,
                    "modo_juego": servidor["modo_juego"],
                    "mapa": mapa_udp or servidor.get("mapa_api", "Unknown"),
                    "modo": modo_udp or servidor.get("modo_api", "Unknown"),
                    "jugadores": jugadores_final,
                    "max_jug": max_udp or servidor.get("max_api", "18"),
                    "ping_txt": ping_txt,
                    "color_ping": color_ping,
                    "pais": servidor.get("pais_api", "Unknown"),
                    "webfront": wf_actual,
                    "lista_jugadores": jugadores_actuales
                }


            ping_guardado = obtener_ping_guardado(key)
            if ping_guardado:
                ping_txt, color_ping = ping_guardado
            else:
                ping_txt, color_ping = "N/A", "#888888"

            return {
                "key": key,
                "ip": servidor["ip"],
                "port": servidor["port"],
                "nombre": normalizar_nombre_cod(servidor["nombre"]),
                "modo_juego": servidor["modo_juego"],
                "mapa": servidor.get("mapa_api", "Unknown"),
                "modo": servidor.get("modo_api", "Unknown"),
                "jugadores": servidor.get("jug_api", 0),
                "max_jug": servidor.get("max_api", "18"),
                "ping_txt": ping_txt,
                "color_ping": color_ping,
                "pais": servidor.get("pais_api", "Unknown"),
                "webfront": wf_actual,
                "lista_jugadores": jugadores_actuales
            }


        resultados = []
        cantidad_workers = min(64, len(copia))

        with ThreadPoolExecutor(max_workers=cantidad_workers) as executor:
            tareas = [executor.submit(procesar, servidor) for servidor in copia]
            for tarea in as_completed(tareas):
                try:
                    resultados.append(tarea.result())
                except Exception:
                    continue

        if resultados:
            root.after(0, lambda datos=resultados: sincronizar_interfaz(datos))
    finally:
        with lock_estado_udp:
            actualizando_udp = False


def volver_arriba_de_las_listas():
    for canvas in canvases.values():
        try:
            if canvas.winfo_exists():
                canvas.yview_moveto(0)
        except tk.TclError:
            pass


def actualizar_insignia_favoritos():
    if insignia_favoritos is None or texto_insignia_favoritos is None:
        return

    cantidad = len(favoritos)
    if cantidad > 0 and not solo_favoritos:
        texto_insignia_favoritos.config(text=str(cantidad))
        insignia_favoritos.place(relx=1.0, x=-1, y=0, anchor="ne")
    else:
        insignia_favoritos.place_forget()

    if boton_favoritos is not None:
        boton_favoritos.config(
            fg="#ffd56a" if solo_favoritos else "#dddddd",
            activeforeground="#ffe3a0"
        )


def alternar_favorito(key):
    if key in favoritos:
        favoritos.remove(key)
    else:
        favoritos.add(key)

    guardar_favoritos()
    actualizar_insignia_favoritos()
    sincronizar_interfaz(ultimos_resultados)

    if solo_favoritos:
        root.after_idle(volver_arriba_de_las_listas)


def alternar_filtro_favoritos():
    global solo_favoritos
    solo_favoritos = not solo_favoritos
    guardar_config()
    actualizar_insignia_favoritos()
    sincronizar_interfaz(ultimos_resultados)
    root.after_idle(volver_arriba_de_las_listas)


def extraer_ping_numerico(ping_txt):
    texto = str(ping_txt or "").strip()
    if texto.endswith(" ms"):
        try:
            return int(texto[:-3].strip())
        except ValueError:
            pass
    return 99999


def aplicar_filtros(resultados):
    texto = ""
    if busqueda_var is not None:
        texto = texto_busqueda_normalizado(busqueda_var.get())

    limite_ping = None
    if max_ping_var is not None:
        seleccion = str(max_ping_var.get() or "All")
        if seleccion.startswith("< "):
            try:
                limite_ping = int(seleccion.replace("< ", "").replace(" ms", ""))
            except ValueError:
                limite_ping = None

    filtrados = []

    for resultado in resultados:
        if ocultar_vacios_var is not None and ocultar_vacios_var.get():
            try:
                if int(resultado.get("jugadores", 0) or 0) <= 0:
                    continue
            except (TypeError, ValueError):
                continue

        if solo_favoritos and resultado["key"] not in favoritos:
            continue

        if limite_ping is not None:
            ping_ms = extraer_ping_numerico(resultado.get("ping_txt"))
            if ping_ms > limite_ping:
                continue

        if texto:
            campos = (
                limpiar_colores(resultado.get("nombre", "")),
                resultado.get("mapa", ""),
                resultado.get("modo", "")
            )
            texto_servidor = texto_busqueda_normalizado(" ".join(campos))
            if texto not in texto_servidor:
                continue

        filtrados.append(resultado)

    return filtrados



def cerrar_aviso_primera_ejecucion():
    global aviso_primera_ejecucion

    if aviso_primera_ejecucion is not None:
        try:
            if aviso_primera_ejecucion.winfo_exists():
                aviso_primera_ejecucion.destroy()
        except tk.TclError:
            pass
        aviso_primera_ejecucion = None


RUTA_ICONO = os.path.join(CARPETA_BASE, "icono.ico")


def aplicar_icono(ventana):
    if os.path.exists(RUTA_ICONO):
        try:
            ventana.iconbitmap(RUTA_ICONO)
        except tk.TclError:
            pass


def mostrar_aviso_primera_ejecucion():
    global aviso_primera_ejecucion

    if not PRIMERA_EJECUCION or aviso_primera_ejecucion is not None:
        return

    ventana = tk.Toplevel(root)
    aplicar_icono(ventana)
    aviso_primera_ejecucion = ventana

    ventana.title("First startup")
    ventana.configure(bg="#131313")
    ventana.resizable(False, False)
    ventana.transient(root)

    ancho, alto = 390, 200
    root.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - ancho) // 2
    y = root.winfo_rooty() + (root.winfo_height() - alto) // 2
    ventana.geometry(f"{ancho}x{alto}+{x}+{y}")

    mensajes = {
        "ES": (
            "¡Primera ejecución!\n\n"
            "Esperá unos segundos mientras se actualiza "
            "la lista de servidores."
        ),
        "EN": (
            "First startup!\n\n"
            "Please wait a few seconds while the server list is updated."
        ),
        "BR": (
            "Primeira execução!\n\n"
            "Aguarde alguns segundos enquanto a lista "
            "de servidores é atualizada."
        )
    }

    def construir_pagina_inicio(idioma):
        def _builder(pagina):
            tk.Label(
                pagina,
                text=mensajes[idioma],
                font=("Segoe UI", 9),
                bg="#131313",
                fg="#dddddd",
                justify="center",
                anchor="center",
                wraplength=340
            ).pack(fill="both", expand=True, padx=12, pady=12)
        return _builder

    pestanas = crear_pestanas_limpias(
        ventana,
        "#131313",
        [(idioma, construir_pagina_inicio(idioma)) for idioma in ("ES", "EN", "BR")]
    )
    pestanas.pack(fill="both", expand=True, padx=12, pady=(12, 6))


    tk.Button(
        ventana,
        text="Close",
        font=("Segoe UI", 9, "bold"),
        bg="#252525",
        fg="white",
        activebackground="#444444",
        activeforeground="white",
        bd=0,
        highlightthickness=0,
        padx=18,
        pady=5,
        cursor="hand2",
        command=cerrar_aviso_primera_ejecucion
    ).pack(anchor="e", padx=12, pady=(4, 12))

    ventana.bind("<Escape>", lambda _event: cerrar_aviso_primera_ejecucion())


def crear_contenedor_con_scroll(padre):
    contenedor = tk.Frame(padre, bg="#090909")
    canvas = tk.Canvas(
        contenedor,
        bg="#090909",
        highlightthickness=0,
        bd=0
    )
    scrollbar = ttk.Scrollbar(
        contenedor,
        orient="vertical",
        command=canvas.yview
    )
    contenido = tk.Frame(canvas, bg="#090909")
    ventana_canvas = canvas.create_window(
        (0, 0),
        window=contenido,
        anchor="nw"
    )

    def actualizar_region(_event=None):
        canvas.configure(scrollregion=canvas.bbox("all"))

    def ajustar_ancho(event):
        canvas.itemconfigure(ventana_canvas, width=event.width)

    def al_mover_scroll(*args):
        scrollbar.set(*args)
        verificar_carga_al_bajar()

    contenido.bind("<Configure>", actualizar_region)
    canvas.bind("<Configure>", ajustar_ancho)
    canvas.configure(yscrollcommand=al_mover_scroll)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    def verificar_carga_al_bajar():
        try:
            _, fin = canvas.yview()
            if fin >= 0.82:
                modo_tab = "t6zm" if canvas is canvases.get("t6zm") else "t6mp"
                total_modo = sum(
                    1 for r in aplicar_filtros(ultimos_resultados)
                    if r["modo_juego"] == modo_tab
                )
                if limite_visible_tabs[modo_tab] < total_modo:
                    limite_visible_tabs[modo_tab] += 35
                    sincronizar_interfaz(ultimos_resultados, forzar=True)
        except tk.TclError:
            pass

    def desplazar_rueda(event):
        global ultimo_scroll_ts
        if event.delta:
            ultimo_scroll_ts = time.time()
            canvas.yview_scroll(int(-event.delta / 120), "units")
            verificar_carga_al_bajar()

    def activar_rueda(_event):
        canvas.bind_all("<MouseWheel>", desplazar_rueda)


    def desactivar_rueda(_event):
        canvas.unbind_all("<MouseWheel>")

    contenedor.bind("<Enter>", activar_rueda)
    contenedor.bind("<Leave>", desactivar_rueda)
    return contenedor, contenido, canvas


def normalizar_url_webfront(url_raw):
    url = str(url_raw or "").strip()
    if not url:
        return ""

    if not url.startswith(("http://", "https://")):
        url = f"http://{url}"

    esquema, resto = url.split("://", 1)
    autoridad, sep_ruta, ruta = resto.partition("/")

    if "@" in autoridad:
        credenciales, _, host_puerto = autoridad.rpartition("@")
        prefijo_auth = f"{credenciales}@"
    else:
        host_puerto = autoridad
        prefijo_auth = ""

    # Si es IPv6 sin corchetes (tiene más de un ':')
    if host_puerto.count(":") > 1 and not host_puerto.startswith("["):
        ip_partes = host_puerto.rsplit(":", 1)
        posible_puerto = ip_partes[1]
        if posible_puerto.isdigit() and 1 <= int(posible_puerto) <= 65535:
            host_puerto = f"[{ip_partes[0]}]:{posible_puerto}"
        else:
            host_puerto = f"[{host_puerto}]"

    return f"{esquema}://{prefijo_auth}{host_puerto}{sep_ruta}{ruta}"


def renderizar_detalle_tarjeta(tarjeta, resultado):
    pais_actual = resultado.get("pais", "Unknown")
    wf_raw = resultado.get("webfront", "")
    jugadores_conectados = resultado.get("lista_jugadores", [])
    cantidad_udp = int(resultado.get("jugadores", 0) or 0)

    firma_detalle = (
        pais_actual,
        wf_raw,
        tuple(jugadores_conectados),
        cantidad_udp > 0
    )
    if tarjeta.get("cache_detalle") == firma_detalle:
        return
    tarjeta["cache_detalle"] = firma_detalle

    tarjeta["lbl_pais"].config(
        text=f"Country: {pais_actual}"
    )

    wf_url = normalizar_url_webfront(wf_raw)



    if wf_url.startswith(("http://", "https://")):
        tarjeta["lbl_webfront"].config(
            text=wf_url,
            fg="#64b5f6",
            font=("Segoe UI", 8, "underline"),
            cursor="hand2"
        )
        tarjeta["lbl_webfront"].bind(
            "<Button-1>",
            lambda _e, u=wf_url: webbrowser.open(u)
        )
    else:
        tarjeta["lbl_webfront"].config(
            text="Not available from API",
            fg="#777777",
            font=("Segoe UI", 8),
            cursor="arrow"
        )
        tarjeta["lbl_webfront"].unbind("<Button-1>")

    for w in tarjeta["marco_jugadores"].winfo_children():
        w.destroy()

    jugadores_conectados = resultado.get("lista_jugadores", [])
    if not jugadores_conectados:
        tk.Label(
            tarjeta["marco_jugadores"],
            text="No players connected",
            font=("Segoe UI", 8),
            bg="#0b0b0b",
            fg="#777777",
            anchor="w"
        ).pack(fill="x")
    else:
        columnas = 4
        for col in range(columnas):
            tarjeta["marco_jugadores"].columnconfigure(
                col, weight=1, uniform="jug_col"
            )

        for idx, (nombre_j, ping_j) in enumerate(jugadores_conectados):
            fila_idx = idx // columnas
            col_idx = idx % columnas

            celda_j = tk.Frame(
                tarjeta["marco_jugadores"],
                bg="#181818",
                highlightbackground="#252525",
                highlightthickness=1,
                padx=8,
                pady=4
            )

            celda_j.grid(
                row=fila_idx,
                column=col_idx,
                sticky="ew",
                padx=3,
                pady=3
            )

            ping_txt = f"{ping_j} ms" if ping_j is not None else "—"
            ping_col = (
                color_para_ping(ping_j) if ping_j is not None else "#888888"
            )
            tk.Label(
                celda_j,
                text=ping_txt,
                font=("Segoe UI", 8, "bold"),
                bg="#181818",
                fg=ping_col,
                anchor="e"
            ).pack(side="right", padx=(4, 0))

            nombre_corto = (
                nombre_j[:11] + "…" if len(nombre_j) > 12 else nombre_j
            )
            tk.Label(
                celda_j,
                text=nombre_corto,
                font=("Segoe UI", 8),
                bg="#181818",
                fg="#e0e0e0",
                anchor="w"
            ).pack(side="left", fill="x", expand=True)

def alternar_detalle_tarjeta(key):
    global tarjeta_expandida_key

    tarjeta = tarjetas_activas.get(key)
    if not tarjeta:
        return

    if tarjeta_expandida_key == key:
        tarjeta_expandida_key = None
        tarjeta["panel_detalle"].pack_forget()
        tarjeta["btn_expandir"].config(text="⌄")
        return

    if tarjeta_expandida_key is not None:
        anterior = tarjetas_activas.get(tarjeta_expandida_key)
        if anterior:
            anterior["panel_detalle"].pack_forget()
            anterior["btn_expandir"].config(text="⌄")

    tarjeta_expandida_key = key
    tarjeta["btn_expandir"].config(text="⌃")
    if tarjeta.get("ultimo_resultado"):
        renderizar_detalle_tarjeta(tarjeta, tarjeta["ultimo_resultado"])
    tarjeta["panel_detalle"].pack(fill="x", pady=(8, 0))
    tarjeta["panel_detalle"].update_idletasks()





def sincronizar_interfaz(resultados, forzar=False):
    global ultimos_resultados, tarjeta_expandida_key

    ultimos_resultados = list(resultados)

    if not forzar and (time.time() - ultimo_scroll_ts) < 0.35:
        return

    resultados_filtrados = aplicar_filtros(ultimos_resultados)

    if resultados_filtrados:
        lbl_estado.config(
            text=f"Active servers: {len(resultados_filtrados)}",
            fg="#888888"
        )
    else:
        lbl_estado.config(
            text="No matching servers",
            fg="#ffb74d"
        )

    grupos_ordenados = {}
    resultados_visibles = []
    usar_orden_ping = bool(
        ordenar_por_ping_var is not None and ordenar_por_ping_var.get()
    )
    for modo in ("t6mp", "t6zm"):
        grupo = [r for r in resultados_filtrados if r["modo_juego"] == modo]
        if usar_orden_ping:
            grupo.sort(
                key=lambda item: (
                    extraer_ping_numerico(item.get("ping_txt")),
                    -int(item.get("jugadores", 0) or 0),
                    item.get("nombre", "")
                )
            )
        else:
            grupo.sort(
                key=lambda item: (item["jugadores"], item["nombre"]),
                reverse=True
            )
        limite = limite_visible_tabs.get(modo, 45)
        recorte = grupo[:limite]
        grupos_ordenados[modo] = recorte
        resultados_visibles.extend(recorte)


    claves = {resultado["key"] for resultado in resultados_visibles}

    for key in list(tarjetas_activas.keys()):
        if key not in claves:
            if tarjeta_expandida_key == key:
                tarjeta_expandida_key = None
            try:
                tarjetas_activas[key]["frame"].destroy()
            except tk.TclError:
                pass
            del tarjetas_activas[key]

    for resultado in resultados_visibles:
        key = resultado["key"]

        if key not in tarjetas_activas:
            contenedor = (
                tab_zm_contenido
                if resultado["modo_juego"] == "t6zm"
                else tab_mp_contenido
            )

            frame = tk.Frame(
                contenedor,
                bg="#131313",
                bd=1,
                relief="solid",
                padx=14,
                pady=10
            )

            fila_superior = tk.Frame(frame, bg="#131313")
            fila_superior.pack(fill="x")

            btn_expandir = tk.Button(
                fila_superior,
                text="⌃" if tarjeta_expandida_key == key else "⌄",
                font=("Segoe UI", 11, "bold"),
                bg="#131313",
                fg="#cccccc",
                activebackground="#131313",
                activeforeground="#ffffff",
                bd=0,
                highlightthickness=0,
                takefocus=False,
                cursor="hand2",
                command=lambda k=key: alternar_detalle_tarjeta(k)
            )
            btn_expandir.pack(side="left", padx=(0, 8))

            info_frame = tk.Frame(fila_superior, bg="#131313")

            lbl_nombre = tk.Text(
                info_frame,
                height=1,
                wrap="none",
                font=("Segoe UI", 11, "bold"),
                bg="#131313",
                bd=0,
                padx=0,
                pady=0,
                highlightthickness=0,
                takefocus=False,
                state="disabled"
            )
            for codigo, color in COLORES_COD.items():
                lbl_nombre.tag_configure(
                    f"cod_{codigo}",
                    foreground=color
                )
            lbl_nombre.pack(fill="x")

            fila_subinfo = tk.Frame(info_frame, bg="#131313")
            fila_subinfo.pack(fill="x", pady=(3, 0))

            lbl_info = tk.Label(
                fila_subinfo,
                text="",
                font=("Segoe UI", 9),
                bg="#131313",
                fg="#bbbbbb",
                width=31,
                anchor="w"
            )
            lbl_info.pack(side="left", padx=(0, 8))




            lbl_jug_actual = tk.Label(
                fila_subinfo,
                text="0",
                font=("Segoe UI", 9, "bold"),
                bg="#131313",
                fg="#6b7280"
            )
            lbl_jug_actual.pack(side="left")

            lbl_jug_max = tk.Label(
                fila_subinfo,
                text="/18",
                font=("Segoe UI", 9),
                bg="#131313",
                fg="#8c939e"
            )
            lbl_jug_max.pack(side="left")

            canvas_barra_jug = tk.Canvas(
                fila_subinfo,
                width=30,
                height=5,
                bg="#131313",
                bd=0,
                highlightthickness=0
            )

            canvas_barra_jug.pack(side="left", padx=(8, 0), pady=(2, 0))

            lbl_full = tk.Label(
                fila_subinfo,
                text="FULL",
                font=("Segoe UI", 7, "bold"),
                bg="#360f0f",
                fg="#f87171",
                highlightbackground="#7f1d1d",
                highlightthickness=1,
                padx=5,
                pady=0
            )


            derecha = tk.Frame(fila_superior, bg="#131313")
            derecha.pack(side="right")
            info_frame.pack(side="left", fill="both", expand=True)

            estrella_servidor = tk.Button(
                derecha,
                text="★",
                font=("Segoe UI Symbol", 15, "bold"),
                width=2,
                bg="#131313",
                fg="#777777",
                activebackground="#131313",
                activeforeground="#ffe3a0",
                bd=0,
                highlightthickness=0,
                takefocus=False,
                cursor="hand2"
            )
            estrella_servidor.pack(side="left", padx=(0, 5))

            lbl_ping = tk.Label(
                derecha,
                text="",
                font=("Segoe UI", 9, "bold"),
                bg="#131313",
                fg="#4caf50",
                width=7
            )
            lbl_ping.pack(side="left", padx=(0, 10))
            datos_servidor = {
                "ip": resultado["ip"],
                "port": resultado["port"],
                "modo_juego": resultado["modo_juego"]
            }

            marco_boton = tk.Frame(
                derecha,
                bg="#131313",
                width=85,
                height=38
            )
            marco_boton.pack(side="right")
            marco_boton.pack_propagate(False)

            boton = tk.Button(
                marco_boton,
                text="JOIN",
                font=("Segoe UI", 9, "bold"),
                width=24,
                bg="#0078d7",
                fg="white",
                activebackground="#198ae6",
                activeforeground="white",
                bd=0,
                highlightthickness=0,
                takefocus=False,
                padx=2,
                pady=7,
                cursor="hand2"
            )


            boton.config(
                command=lambda d=datos_servidor, b=boton:
                conectar_servidor(d, b)
            )
            boton.pack(fill="both", expand=True)

            estrella_servidor.config(
                command=lambda k=key: alternar_favorito(k)
            )

            panel_detalle = tk.Frame(
                frame,
                bg="#0e0e0e",
                bd=1,
                relief="solid",
                padx=10,
                pady=8
            )

            lbl_pais = tk.Label(
                panel_detalle,
                text="Country: Unknown",
                font=("Segoe UI", 8),
                bg="#0e0e0e",
                fg="#cccccc",
                anchor="w"
            )
            lbl_pais.pack(fill="x", pady=1)

            fila_wf = tk.Frame(panel_detalle, bg="#0e0e0e")
            fila_wf.pack(fill="x", pady=1)

            tk.Label(
                fila_wf,
                text="Webfront: ",
                font=("Segoe UI", 8),
                bg="#0e0e0e",
                fg="#cccccc"
            ).pack(side="left")

            lbl_webfront = tk.Label(
                fila_wf,
                text="Not available from API",
                font=("Segoe UI", 8),
                bg="#0e0e0e",
                fg="#777777",
                anchor="w"
            )
            lbl_webfront.pack(side="left")

            tk.Label(
                panel_detalle,
                text="Connected players:",
                font=("Segoe UI", 8, "bold"),
                bg="#0e0e0e",
                fg="#bbbbbb",
                anchor="w"
            ).pack(fill="x", pady=(6, 2))

            marco_jugadores = tk.Frame(
                panel_detalle,
                bg="#0b0b0b",
                padx=8,
                pady=5
            )
            marco_jugadores.pack(fill="x")

            if tarjeta_expandida_key == key:
                panel_detalle.pack(fill="x", pady=(8, 0))

            tarjetas_activas[key] = {
                "frame": frame,
                "fila_superior": fila_superior,
                "btn_expandir": btn_expandir,
                "panel_detalle": panel_detalle,
                "lbl_pais": lbl_pais,
                "lbl_webfront": lbl_webfront,
                "marco_jugadores": marco_jugadores,
                "lbl_nombre": lbl_nombre,
                "lbl_info": lbl_info,
                "lbl_jug_actual": lbl_jug_actual,
                "lbl_jug_max": lbl_jug_max,
                "canvas_barra_jug": canvas_barra_jug,
                "lbl_full": lbl_full,
                "lbl_ping": lbl_ping,
                "estrella": estrella_servidor,
                "datos": datos_servidor,
                "nombre_raw": None,
                "ultimo_resultado": None,
                "cache_visual": ()
            }

        tarjeta = tarjetas_activas[key]
        tarjeta["ultimo_resultado"] = resultado
        tarjeta["datos"]["ip"] = resultado["ip"]
        tarjeta["datos"]["port"] = resultado["port"]
        tarjeta["datos"]["modo_juego"] = resultado["modo_juego"]

        if tarjeta["nombre_raw"] != resultado["nombre"]:
            actualizar_nombre_cod(
                tarjeta["lbl_nombre"],
                resultado["nombre"]
            )
            tarjeta["nombre_raw"] = resultado["nombre"]

        mapa_modo = f"{resultado['mapa']} · {resultado['modo']}"
        if len(mapa_modo) > 33:
            mapa_modo = mapa_modo[:32] + "…"
        texto_info = mapa_modo




        jug_actual = resultado["jugadores"]
        jug_max = resultado["max_jug"]
        color_jug = color_para_ocupacion(jug_actual, jug_max)

        try:
            esta_lleno = int(jug_max) > 0 and int(jug_actual) >= int(jug_max)
        except (TypeError, ValueError):
            esta_lleno = False

        es_fav = key in favoritos
        estado_visual = (
            texto_info,
            jug_actual,
            jug_max,
            color_jug,
            esta_lleno,
            resultado["ping_txt"],
            resultado["color_ping"],
            es_fav
        )

        if tarjeta["cache_visual"] != estado_visual:
            tarjeta["cache_visual"] = estado_visual
            tarjeta["lbl_info"].config(text=texto_info)
            tarjeta["lbl_jug_actual"].config(text=str(jug_actual), fg=color_jug)
            tarjeta["lbl_jug_max"].config(text=f"/{jug_max}")
            dibujar_barra_jugadores(
                tarjeta["canvas_barra_jug"],
                jug_actual,
                jug_max,
                color_jug
            )
            if esta_lleno:
                tarjeta["lbl_full"].pack(side="left", padx=(8, 0))
            else:
                tarjeta["lbl_full"].pack_forget()

            tarjeta["estrella"].config(
                fg="#ffd56a" if es_fav else "#777777",
                activeforeground="#ffe3a0"
            )
            tarjeta["lbl_ping"].config(
                text=resultado["ping_txt"],
                fg=resultado["color_ping"]
            )


        if tarjeta_expandida_key == key:
            renderizar_detalle_tarjeta(tarjeta, resultado)

    for modo in ("t6mp", "t6zm"):
        nuevo_orden = [item["key"] for item in grupos_ordenados[modo]]

        if orden_actual_tabs[modo] != nuevo_orden:
            orden_actual_tabs[modo] = nuevo_orden
            for key in nuevo_orden:
                tarjeta = tarjetas_activas.get(key)
                if tarjeta:
                    tarjeta["frame"].pack_forget()
                    tarjeta["frame"].pack(fill="x", padx=4, pady=6)

    actualizar_insignia_favoritos()




def cambiar_filtro_vacios():
    limite_visible_tabs["t6mp"] = 45
    limite_visible_tabs["t6zm"] = 45
    guardar_config()
    sincronizar_interfaz(ultimos_resultados, forzar=True)
    root.after_idle(volver_arriba_de_las_listas)


def cambiar_busqueda(*_args):
    limite_visible_tabs["t6mp"] = 45
    limite_visible_tabs["t6zm"] = 45
    sincronizar_interfaz(ultimos_resultados, forzar=True)
    if any(
        canvas.winfo_exists() and canvas.yview()[0] > 0.0
        for canvas in canvases.values()
    ):
        root.after_idle(volver_arriba_de_las_listas)




def limpiar_busqueda():
    if busqueda_var is not None:
        busqueda_var.set("")
    if entrada_busqueda is not None:
        entrada_busqueda.focus_set()


def sincronizar_plutonium_en_cache():
    global datos_plutonium_cache, ultimo_fetch_plutonium, buscando_plutonium

    with lock_estado_plutonium:
        if buscando_plutonium:
            return False
        buscando_plutonium = True

    try:
        nuevos = obtener_datos_desde_plutonium()
        if nuevos:
            jugadores_udp_activos = {
                res["key"]: int(res.get("jugadores", 0) or 0)
                for res in ultimos_resultados
            }
            for key, prev_info in datos_plutonium_cache.items():
                nuevo_info = nuevos.get(key)
                prev_jugs = prev_info.get("jugadores", [])
                if (
                    nuevo_info is not None
                    and not nuevo_info.get("jugadores")
                    and prev_jugs
                    and jugadores_udp_activos.get(key, 0) > 0
                ):
                    nuevo_info["jugadores"] = prev_jugs

            datos_plutonium_cache = nuevos
            ultimo_fetch_plutonium = time.time()
            return True
    except Exception:
        pass
    finally:
        with lock_estado_plutonium:
            buscando_plutonium = False
    return False


def tarea_refrescar_plutonium_rapido():
    if not sincronizar_plutonium_en_cache():
        return

    def aplicar_jugadores_frescos():
        with lock_servidores:
            mapa_srvs = {s["key"]: s for s in servidores_descubiertos}

        for res in ultimos_resultados:
            info_p = datos_plutonium_cache.get(res["key"])
            if info_p is not None:
                jugs_p = info_p.get("jugadores", [])
                res["lista_jugadores"] = jugs_p
                srv_cache = mapa_srvs.get(res["key"])
                if not (srv_cache and srv_cache.get("udp_ok")):
                    res["jugadores"] = len(jugs_p)
                    if srv_cache:
                        srv_cache["jug_api"] = len(jugs_p)
                nombre_p = info_p.get("nombre", "")
                if nombre_p and (
                    tiene_colores_cod(nombre_p)
                    or not tiene_colores_cod(res.get("nombre", ""))
                ):
                    res["nombre"] = nombre_p

        if ultimos_resultados:
            sincronizar_interfaz(ultimos_resultados, forzar=True)


    root.after(0, aplicar_jugadores_frescos)




INTERVALO_AUTO_REFRESH = 20
temporizador_auto_refresh = None


def ejecutar_actualizacion_completa(es_manual=False):
    global temporizador_auto_refresh

    if temporizador_auto_refresh is not None:
        try:
            root.after_cancel(temporizador_auto_refresh)
        except tk.TclError:
            pass
        temporizador_auto_refresh = None

    if es_manual:
        lbl_estado.config(text="Searching servers...", fg="#ffb74d")

    threading.Thread(target=actualizar_estado_udp, daemon=True).start()
    threading.Thread(
        target=tarea_refrescar_plutonium_rapido,
        daemon=True
    ).start()
    threading.Thread(
        target=tarea_descubrir_en_segundo_plano,
        daemon=True
    ).start()

    temporizador_auto_refresh = root.after(
        INTERVALO_AUTO_REFRESH * 1000,
        ciclo_auto_refresh
    )



def refrescar_manual():
    ejecutar_actualizacion_completa(es_manual=True)


def ciclo_auto_refresh():
    ejecutar_actualizacion_completa(es_manual=False)







def abrir_about():
    ventana = tk.Toplevel(root)
    aplicar_icono(ventana)
    ventana.title("About")

    ventana.configure(bg="#131313")
    ventana.resizable(False, False)
    ventana.transient(root)
    ventana.grab_set()

    ancho, alto = 480, 385
    root.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - ancho) // 2
    y = root.winfo_rooty() + (root.winfo_height() - alto) // 2
    ventana.geometry(f"{ancho}x{alto}+{x}+{y}")

    descripciones = {
        "ES": (
            "Explorador de servidores de Plutonium T6 (Multiplayer y Zombies).\n\n"
            "• Conexión directa: Presione JOIN para iniciar el juego y conectarse "
            "automáticamente al servidor (si ya se encuentra en una partida, se desconectará "
            "y cambiará de servidor de forma automática).\n"
            "• Información en tiempo real: Visualice el mapa actual, el modo de juego, "
            "los jugadores activos y su latencia real.\n"
            "• Carga inmediata: Almacena la lista de servidores localmente para un inicio rápido."
        ),
        "EN": (
            "Server browser for Plutonium T6 (Multiplayer & Zombies).\n\n"
            "• Direct connection: Press JOIN to launch the game and join the server "
            "automatically (if you are already in a match, it will disconnect and switch "
            "servers for you).\n"
            "• Real-time information: View the current map, game mode, active players, "
            "and your actual latency.\n"
            "• Instant loading: Caches the server list locally for a fast startup."
        ),
        "BR": (
            "Navegador de servidores do Plutonium T6 (Multiplayer e Zombies).\n\n"
            "• Conexão direta: Pressione JOIN para iniciar o jogo e conectar-se "
            "automaticamente ao servidor (caso já esteja em uma partida, ele será "
            "desconectado e transferido para o novo servidor automaticamente).\n"
            "• Informações em tempo real: Visualize o mapa atual, o modo de jogo, "
            "os jogadores ativos e a sua latência real.\n"
            "• Carregamento imediato: Armazena a lista de servidores localmente para uma inicialização rápida."
        )
    }

    def copiar_correo(lbl):
        try:
            ventana.clipboard_clear()
            ventana.clipboard_append("vedtyo@gmail.com")
            lbl.config(
                text="vedtyo@gmail.com  (Copied!)",
                fg="#4caf50"
            )
            ventana.after(
                1800,
                lambda: lbl.winfo_exists() and lbl.config(
                    text="vedtyo@gmail.com",
                    fg="#64b5f6"
                )
            )
        except tk.TclError:
            pass

    def construir_pagina_about(idioma):
        def _builder(pagina):
            tk.Label(
                pagina,
                text="T6 Server Launcher",
                font=("Segoe UI", 10, "bold"),
                bg="#131313",
                fg="#ffffff"
            ).pack(anchor="w", padx=14, pady=(12, 8))

            tk.Label(
                pagina,
                text=descripciones[idioma],
                font=("Segoe UI", 9),
                bg="#131313",
                fg="#cccccc",
                justify="left",
                anchor="nw",
                wraplength=425
            ).pack(fill="x", padx=14, pady=(2, 10))

            card = tk.Frame(
                pagina,
                bg="#181818",
                bd=1,
                relief="solid",
                padx=12,
                pady=8
            )
            card.pack(fill="x", padx=14, pady=(0, 8))

            datos_about = [
                ("Version:", "1.9.0"),
                ("Created by:", "LTDA-lab"),
                ("Contact:", "vedtyo@gmail.com"),
                ("Updates:", "https://github.com" + "/LTDA-lab/T6-Server-Launcher/releases")
            ]

            for etiqueta, valor in datos_about:
                fila = tk.Frame(card, bg="#181818")
                fila.pack(fill="x", pady=1)

                tk.Label(
                    fila,
                    text=etiqueta,
                    font=("Segoe UI", 8, "bold"),
                    bg="#181818",
                    fg="#aaaaaa",
                    width=11,
                    anchor="w"
                ).pack(side="left")

                color = "#4caf50" if etiqueta == "Created by:" else "#64b5f6"
                lbl = tk.Label(
                    fila,
                    text=valor,
                    font=(
                        "Segoe UI",
                        8,
                        "underline"
                        if etiqueta in ("Contact:", "Updates:")
                        else "bold"
                    ),
                    bg="#181818",
                    fg=color,
                    cursor=(
                        "hand2"
                        if etiqueta in ("Contact:", "Updates:")
                        else "arrow"
                    ),
                    anchor="w"
                )
                lbl.pack(side="left")

                if etiqueta == "Contact:":
                    lbl.bind(
                        "<Button-1>",
                        lambda _e, l=lbl: copiar_correo(l)
                    )
                elif etiqueta == "Updates:":
                    lbl.bind(
                        "<Button-1>",
                        lambda _e: webbrowser.open(
                            "https://github.com" + "/LTDA-lab/T6-Server-Launcher/releases"
                        )
                    )

        return _builder

    notebook_about = crear_pestanas_limpias(
        ventana,
        "#131313",
        [(idioma, construir_pagina_about(idioma)) for idioma in ("ES", "EN", "BR")]
    )
    notebook_about.pack(fill="both", expand=True, padx=12, pady=(12, 8))

    tk.Button(
        ventana,
        text="Close",
        font=("Segoe UI", 9, "bold"),
        bg="#252525",
        fg="white",
        activebackground="#444444",
        activeforeground="white",
        bd=0,
        highlightthickness=0,
        padx=18,
        pady=5,
        cursor="hand2",
        command=ventana.destroy
    ).pack(anchor="e", padx=12, pady=(4, 12))

    ventana.bind("<Escape>", lambda _event: ventana.destroy())



# --- INTERFAZ GRÁFICA ---
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        "LTDA.T6ServerLauncher.1"
    )
except Exception:
    pass

root = tk.Tk()
aplicar_icono(root)
root.title("T6 Server Launcher")
root.geometry("670x540")
root.configure(bg="#090909")
root.resizable(False, False)



ocultar_vacios_var = tk.BooleanVar(
    master=root,
    value=config_inicial["ocultar_vacios"]
)
ordenar_por_ping_var = tk.BooleanVar(
    master=root,
    value=config_inicial["ordenar_por_ping"]
)
max_ping_var = tk.StringVar(
    master=root,
    value=config_inicial["max_ping"]
)
busqueda_var = tk.StringVar(master=root)


style = ttk.Style()
style.theme_use("default")


header = tk.Frame(root, bg="#090909")
header.pack(fill="x", padx=20, pady=(15, 8))

titulo_frame = tk.Frame(header, bg="#090909")
titulo_frame.pack(side="left")

tk.Label(
    titulo_frame,
    text="T6 ",
    font=("Segoe UI", 14, "bold"),
    bg="#090909",
    fg="#e65100"
).pack(side="left")


tk.Label(
    titulo_frame,
    text="Server Launcher",
    font=("Segoe UI", 14, "bold"),
    bg="#090909",
    fg="#ffffff"
).pack(side="left")

btn_refresh = tk.Button(
    header,
    text="↻ Refresh",
    font=("Segoe UI", 9, "bold"),
    bg="#1d1d1d",
    fg="#ffffff",
    activebackground="#2c2c2c",
    activeforeground="#ffffff",
    bd=0,
    highlightthickness=0,
    padx=8,
    pady=4,
    cursor="hand2",
    command=refrescar_manual
)
btn_refresh.pack(side="right")

lbl_estado = tk.Label(
    header,
    text="Searching servers...",
    font=("Segoe UI", 9),
    bg="#090909",
    fg="#ffb74d"
)
lbl_estado.pack(side="right", padx=(0, 8))

btn_about = tk.Button(
    header,
    text="About",
    font=("Segoe UI", 8, "bold"),
    bg="#181818",
    fg="#aaaaaa",
    activebackground="#252525",
    activeforeground="#ffffff",
    bd=0,
    highlightthickness=0,
    padx=7,
    pady=4,
    cursor="hand2",
    command=abrir_about
)
btn_about.pack(side="right", padx=(0, 7))

chk_ocultar_vacios = tk.Checkbutton(
    header,
    text="Hide empty",
    variable=ocultar_vacios_var,
    command=cambiar_filtro_vacios,
    font=("Segoe UI", 8),
    bg="#090909",
    fg="#aaaaaa",
    activebackground="#090909",
    activeforeground="#ffffff",
    selectcolor="#181818",
    bd=0,
    highlightthickness=0,
    padx=2,
    pady=2,
    cursor="hand2"
)
chk_ocultar_vacios.pack(side="right", padx=(0, 7))

barra_filtros = tk.Frame(root, bg="#090909")
barra_filtros.pack(fill="x", padx=20, pady=(8, 0))

grupo_ping = tk.Frame(barra_filtros, bg="#090909")
grupo_ping.pack(side="left", anchor="w", pady=(5, 0))

chk_ordenar_ping = tk.Checkbutton(
    grupo_ping,
    text="Sort by ping",
    variable=ordenar_por_ping_var,
    command=cambiar_filtro_vacios,
    font=("Segoe UI", 8),
    bg="#090909",
    fg="#aaaaaa",
    activebackground="#090909",
    activeforeground="#ffffff",
    selectcolor="#181818",
    bd=0,
    highlightthickness=0,
    padx=2,
    pady=2,
    cursor="hand2"
)
chk_ordenar_ping.pack(side="left", padx=(0, 8))

tk.Label(
    grupo_ping,
    text="Ping:",
    font=("Segoe UI", 8, "bold"),
    bg="#090909",
    fg="#bbbbbb"
).pack(side="left", padx=(0, 4))

menu_max_ping = tk.OptionMenu(
    grupo_ping,
    max_ping_var,
    "All",
    "< 80 ms",
    "< 120 ms",
    "< 180 ms",
    command=lambda _v: cambiar_filtro_vacios()
)
menu_max_ping.config(
    font=("Segoe UI", 8, "bold"),
    bg="#181818",
    fg="#dddddd",
    activebackground="#252525",
    activeforeground="#ffffff",
    highlightthickness=0,
    bd=0,
    padx=6,
    pady=2,
    cursor="hand2"
)
menu_max_ping["menu"].config(
    font=("Segoe UI", 8),
    bg="#181818",
    fg="#dddddd",
    activebackground="#0078d7",
    activeforeground="#ffffff",
    bd=0
)
menu_max_ping.pack(side="left")

grupo_busqueda_favoritos = tk.Frame(barra_filtros, bg="#090909")

grupo_busqueda_favoritos.pack(side="right", anchor="e", pady=(5, 0))

tk.Label(
    grupo_busqueda_favoritos,
    text="Search:",
    font=("Segoe UI", 9, "bold"),
    bg="#090909",
    fg="#bbbbbb"
).pack(side="left", padx=(0, 7))

campo_busqueda = tk.Frame(grupo_busqueda_favoritos, bg="#181818")
campo_busqueda.pack(side="left")

entrada_busqueda = tk.Entry(
    campo_busqueda,
    textvariable=busqueda_var,
    font=("Segoe UI", 9),
    width=28,
    bg="#181818",
    fg="#ffffff",
    insertbackground="#ffffff",
    relief="flat",
    bd=0
)
entrada_busqueda.pack(side="left", ipady=5, padx=(7, 0))

boton_limpiar_busqueda = tk.Button(
    campo_busqueda,
    text="×",
    font=("Segoe UI", 13, "bold"),
    bg="#181818",
    fg="#aaaaaa",
    activebackground="#252525",
    activeforeground="#ffffff",
    bd=0,
    highlightthickness=0,
    padx=7,
    pady=0,
    cursor="hand2",
    command=limpiar_busqueda
)
boton_limpiar_busqueda.pack(side="left")

busqueda_var.trace_add("write", cambiar_busqueda)

contenedor_boton_favoritos = tk.Frame(
    grupo_busqueda_favoritos,
    bg="#181818",
    width=38
)
contenedor_boton_favoritos.pack(side="left", fill="y", padx=(8, 0))
contenedor_boton_favoritos.pack_propagate(False)

boton_favoritos = tk.Button(
    contenedor_boton_favoritos,
    text="★",
    font=("Segoe UI", 14, "bold"),
    bg="#181818",
    fg="#dddddd",
    activebackground="#252525",
    activeforeground="#ffe3a0",
    bd=0,
    highlightthickness=0,
    takefocus=False,
    anchor="center",
    justify="center",
    padx=0,
    pady=0,
    cursor="hand2",
    command=alternar_filtro_favoritos
)
boton_favoritos.pack(fill="both", expand=True)

insignia_favoritos = tk.Frame(
    contenedor_boton_favoritos,
    bg="#d84315",
    width=17,
    height=17
)
insignia_favoritos.pack_propagate(False)

texto_insignia_favoritos = tk.Label(
    insignia_favoritos,
    text="0",
    font=("Segoe UI", 7, "bold"),
    bg="#d84315",
    fg="#ffffff"
)
texto_insignia_favoritos.pack(fill="both", expand=True)

def crear_tab_mp(padre):
    global tab_mp, tab_mp_contenido, canvas_mp
    tab_mp, tab_mp_contenido, canvas_mp = crear_contenedor_con_scroll(padre)
    canvases["t6mp"] = canvas_mp
    tab_mp.pack(fill="both", expand=True)

def crear_tab_zm(padre):
    global tab_zm, tab_zm_contenido, canvas_zm
    tab_zm, tab_zm_contenido, canvas_zm = crear_contenedor_con_scroll(padre)
    canvases["t6zm"] = canvas_zm
    tab_zm.pack(fill="both", expand=True)

notebook = crear_pestanas_limpias(
    root,
    "#090909",
    [
        ("Multiplayer", crear_tab_mp),
        ("Zombies", crear_tab_zm)
    ]
)
notebook.pack(fill="both", expand=True, padx=20, pady=(0, 15))


actualizar_insignia_favoritos()

if servidores_descubiertos:
    root.after(
        0,
        lambda datos=convertir_cache_a_resultados(servidores_descubiertos):
        sincronizar_interfaz(datos)
    )

if PRIMERA_EJECUCION:
    mostrar_aviso_primera_ejecucion()

threading.Thread(
    target=tarea_refrescar_plutonium_rapido,
    daemon=True
).start()

threading.Thread(
    target=tarea_descubrir_en_segundo_plano,
    daemon=True
).start()

temporizador_auto_refresh = root.after(
    INTERVALO_AUTO_REFRESH * 1000,
    ciclo_auto_refresh
)

root.mainloop()









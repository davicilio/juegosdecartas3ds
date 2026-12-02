#!/usr/bin/env python3
"""Descarga tus seguidores y seguidos de X (Twitter) y, opcionalmente, a quién
sigue cada una de las cuentas que sigues. Genera un `datos.json` que se abre
con `index.html`.

Necesita un Bearer Token de la API de X (https://developer.x.com). El acceso
a las listas de seguidores/seguidos es de pago y tiene límites de peticiones:
el script espera solo cuando X dice que hay que esperar y guarda lo que ya ha
descargado en `cache/`, así que se puede cortar y volver a lanzar.

Uso:
    export X_BEARER_TOKEN="..."
    python3 descargar_x.py TU_USUARIO                 # todo
    python3 descargar_x.py TU_USUARIO --sin-coincidencias   # solo tus listas
    python3 descargar_x.py TU_USUARIO --archivo carpeta/data  # tus listas desde
                                                      # la exportación de X
Solo usa la biblioteca estándar de Python.
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.x.com/2"
CAMPOS = "username,name,profile_image_url,public_metrics"


def peticion(token, ruta, params=None):
    url = API + ruta
    if params:
        url += "?" + urllib.parse.urlencode(params)
    while True:
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                reset = int(e.headers.get("x-rate-limit-reset", time.time() + 900))
                espera = max(reset - int(time.time()), 5) + 2
                print(f"  Límite de la API: espero {espera // 60} min {espera % 60} s...",
                      flush=True)
                time.sleep(espera)
                continue
            cuerpo = e.read().decode("utf-8", "replace")
            raise RuntimeError(f"Error {e.code} en {ruta}: {cuerpo}") from None


def lista(token, user_id, tipo, usuarios):
    """tipo = 'following' o 'followers'. Devuelve lista de ids y rellena usuarios."""
    ids, pagina = [], None
    while True:
        params = {"max_results": 1000, "user.fields": CAMPOS}
        if pagina:
            params["pagination_token"] = pagina
        datos = peticion(token, f"/users/{user_id}/{tipo}", params)
        for u in datos.get("data", []):
            ids.append(u["id"])
            usuarios.setdefault(u["id"], resumen(u))
        pagina = datos.get("meta", {}).get("next_token")
        if not pagina:
            return ids


def resumen(u):
    m = u.get("public_metrics", {})
    return {
        "username": u.get("username"),
        "name": u.get("name"),
        "img": u.get("profile_image_url"),
        "followers": m.get("followers_count"),
        "following": m.get("following_count"),
    }


def leer_archivo_x(ruta):
    """Lee following.js / follower.js de la exportación de datos de X."""
    with open(ruta, encoding="utf-8") as f:
        texto = f.read()
    datos = json.loads(texto[texto.index("=") + 1:])
    return [list(d.values())[0]["accountId"] for d in datos]


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("usuario", help="tu @usuario (sin @)")
    ap.add_argument("--salida", default="datos.json")
    ap.add_argument("--cache", default="cache")
    ap.add_argument("--sin-coincidencias", action="store_true",
                    help="no descarga a quién sigue cada cuenta que sigues")
    ap.add_argument("--max-cuentas", type=int, default=0,
                    help="para coincidencias, mira solo las N primeras cuentas que sigues")
    ap.add_argument("--archivo",
                    help="carpeta 'data' de la exportación de X (usa su following.js "
                         "y follower.js en vez de la API para tus listas)")
    a = ap.parse_args()

    token = os.environ.get("X_BEARER_TOKEN")
    if not token:
        sys.exit("Falta la variable de entorno X_BEARER_TOKEN.")
    os.makedirs(a.cache, exist_ok=True)

    yo = peticion(token, f"/users/by/username/{a.usuario.lstrip('@')}",
                  {"user.fields": CAMPOS})["data"]
    usuarios = {yo["id"]: resumen(yo)}
    print(f"Cuenta: @{yo['username']} ({yo['id']})")

    if a.archivo:
        seguidos = leer_archivo_x(os.path.join(a.archivo, "following.js"))
        seguidores = leer_archivo_x(os.path.join(a.archivo, "follower.js"))
    else:
        print("Descargando a quién sigues...", flush=True)
        seguidos = lista(token, yo["id"], "following", usuarios)
        print("Descargando tus seguidores...", flush=True)
        seguidores = lista(token, yo["id"], "followers", usuarios)
    print(f"Sigues a {len(seguidos)}, te siguen {len(seguidores)}.")

    siguen_a = {}
    if not a.sin_coincidencias:
        objetivo = seguidos[:a.max_cuentas] if a.max_cuentas else seguidos
        for i, uid in enumerate(objetivo, 1):
            fichero = os.path.join(a.cache, f"{uid}.json")
            if os.path.exists(fichero):
                with open(fichero, encoding="utf-8") as f:
                    guardado = json.load(f)
            else:
                nombre = usuarios.get(uid, {}).get("username") or uid
                print(f"[{i}/{len(objetivo)}] A quién sigue @{nombre}...", flush=True)
                parcial = {}
                try:
                    ids = lista(token, uid, "following", parcial)
                except RuntimeError as e:  # cuenta protegida, suspendida...
                    print("  ", e)
                    ids, parcial = [], {}
                guardado = {"ids": ids, "usuarios": parcial}
                with open(fichero, "w", encoding="utf-8") as f:
                    json.dump(guardado, f)
            siguen_a[uid] = guardado["ids"]
            for k, v in guardado["usuarios"].items():
                usuarios.setdefault(k, v)

    # Solo guardamos los datos de las cuentas que salen en algún resultado
    # (tus listas y las cuentas que siguen al menos 2 de tus seguidos).
    cuenta = {}
    for ids in siguen_a.values():
        for x in ids:
            cuenta[x] = cuenta.get(x, 0) + 1
    utiles = set(seguidos) | set(seguidores) | {yo["id"]}
    utiles |= {x for x, n in cuenta.items() if n >= 2}
    salida = {
        "yo": yo["id"],
        "generado": time.strftime("%Y-%m-%d %H:%M"),
        "usuarios": {k: v for k, v in usuarios.items() if k in utiles},
        "seguidos": seguidos,
        "seguidores": seguidores,
        "siguenA": {k: [x for x in v if x in utiles] for k, v in siguen_a.items()},
    }
    with open(a.salida, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False)
    print(f"Listo: {a.salida}. Ábrelo con index.html.")


if __name__ == "__main__":
    main()

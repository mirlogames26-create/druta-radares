# -*- coding: utf-8 -*-
"""Baja las fuentes de los radares a datos/: el inventario de la DGT (NAP, DATEX II) y los radares de OpenStreetMap
de Espana y Portugal (Overpass: velocidad y tramo; camaras de semaforo). Si falla la DGT o los de velocidad, sale con
error y no se toca radares.json (se queda el de la semana anterior); si fallan solo los semaforos, sigue y
unir_radares.py usa los semaforos de la lista anterior (14-12-2026)."""
import os, sys, json, time, shutil, urllib.request, urllib.parse
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos"); os.makedirs(DATOS, exist_ok=True)
# 23-12-2026: copia de la ultima descarga buena de OSM, guardada en el repositorio (cache/), para no parar
# la actualizacion cuando todos los servidores de Overpass fallan a la vez (Action del 21-12-2026)
CACHE = os.path.join(RAIZ, "cache"); os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "druta-radares/1.0 (+https://github.com/mirlogames26-create/druta-radares)"}
DGT = "https://nap.dgt.es/datex2/dgt/PredefinedLocationsPublication/radares/content.xml"
# 7-12-2026: la Action fallo (los tres servidores de Overpass respondian con error); se anade el de maps.mail.ru,
# que si contesta, y se reintenta tres veces con dos minutos de espera
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
AREAS = 'area["ISO3166-1"="ES"][admin_level=2]->.es;area["ISO3166-1"="PT"][admin_level=2]->.pt;'
Q_VEL = ('[out:json][timeout:600];' + AREAS +
         '(node["highway"="speed_camera"](area.es);node["highway"="speed_camera"](area.pt);'
         'rel["type"="enforcement"]["enforcement"~"maxspeed|average_speed"](area.es);'
         'rel["type"="enforcement"]["enforcement"~"maxspeed|average_speed"](area.pt););out geom;')
Q_SEM = ('[out:json][timeout:600];' + AREAS +
         '(rel["type"="enforcement"]["enforcement"="traffic_signals"](area.es);'
         'rel["type"="enforcement"]["enforcement"="traffic_signals"](area.pt);'
         'node["enforcement"="traffic_signals"](area.es);node["enforcement"="traffic_signals"](area.pt););out geom;')

def get(url, data=None, timeout=660):
    req = urllib.request.Request(url, data=data, headers=UA)
    return urllib.request.urlopen(req, timeout=timeout).read()

def overpass(q, nombre, obligatorio=True):
    for intento in range(3):
        for ep in OVERPASS:
            try:
                d = get(ep, urllib.parse.urlencode({"data": q}).encode())
                n = len(json.loads(d.decode("utf-8")).get("elements", []))
                if n == 0: raise ValueError("respuesta vacia")
                open(os.path.join(DATOS, nombre), "wb").write(d)
                shutil.copyfile(os.path.join(DATOS, nombre), os.path.join(CACHE, nombre))
                print("OK", nombre, n, "elementos de", ep); return
            except Exception as ex:
                print("  fallo", ep, ex)
        time.sleep(120)
    if obligatorio:
        c = os.path.join(CACHE, nombre)
        if not os.path.exists(c): sys.exit("No se pudo bajar " + nombre + " y no hay copia en cache/")
        shutil.copyfile(c, os.path.join(DATOS, nombre))
        print("AVISO: no se pudo bajar", nombre, "- se usa la ultima descarga buena (cache/)"); return
    # 14-12-2026: la Action fallo otra vez porque los servidores no daban los semaforos (consulta pesada) aunque si los
    # radares de velocidad. Los semaforos ya no paran la actualizacion: unir_radares.py usa los de la semana anterior.
    f = os.path.join(DATOS, nombre)
    if os.path.exists(f): os.remove(f)
    print("AVISO: no se pudo bajar", nombre, "- se usan los de la lista anterior")

x = get(DGT, timeout=180)
if b"CabinasCinemometro" not in x: sys.exit("La DGT no ha devuelto el inventario de radares")
open(os.path.join(DATOS, "radares_dgt.xml"), "wb").write(x); print("OK DGT", len(x), "bytes")
overpass(Q_VEL, "osm_todos.json")
overpass(Q_SEM, "osm_semaforos.json", obligatorio=False)

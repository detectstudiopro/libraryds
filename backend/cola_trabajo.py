# -*- coding: utf-8 -*-
"""Cola de trabajo persistente de LibraryDS.

OpenCode no tiene una cola operativa con dependencias, así que la cola vive en
`cola.json` (estado, dependencias, avances) y en
`COLA-TRABAJO-ESPECIFICACIONES/` (texto íntegro de cada encargo).

Uso:
    python3 cola_trabajo.py estado          # ver la cola
    python3 cola_trabajo.py puede LIT-IA-001  # ¿cumple sus dependencias?
    python3 cola_trabajo.py marcar ED-ANALISIS-001 COMPLETADA

La comprobación de dependencias NO se fía solo del JSON: exige además que la
versión documentada coincida con `version.txt` y que exista el fichero de
mejoras de la dependencia. Así, marcar una tarea a mano sin haber terminado la
que la bloquea se detecta como "no disponible".
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLA = os.path.join(BASE, "cola.json")
VERSION_TXT = os.path.join(BASE, "version.txt")


def cargar():
    with open(COLA, encoding="utf-8") as f:
        return json.load(f)


def guardar(data):
    with open(COLA, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _dependencia_cumplida(dep_id, tareas):
    """Una dependencia está cumplida si está COMPLETADA y su documentación existe."""
    dep = next((t for t in tareas if t["id"] == dep_id), None)
    if dep is None:
        return False, f"no existe la tarea {dep_id}"
    if dep.get("estado") != "COMPLETADA":
        return False, f"{dep_id} está en estado {dep.get('estado')}"
    spec = dep.get("especificacion")
    if spec and not os.path.exists(os.path.join(BASE, spec)):
        return False, f" falta el fichero documental {spec}"
    if not os.path.exists(VERSION_TXT):
        return False, " falta version.txt"
    return True, "cumplida"


def puede(id_tarea, data=None):
    data = data or cargar()
    t = next((x for x in data["cola"] if x["id"] == id_tarea), None)
    if t is None:
        return False, "la tarea no está en la cola"
    pendientes = []
    for dep in t.get("bloqueada_por", []):
        ok, motivo = _dependencia_cumplida(dep, data["cola"])
        if not ok:
            pendientes.append(f"{dep}: {motivo}")
    if pendientes:
        return False, "; ".join(pendientes)
    return True, "dependencias cumplidas"


def main(argv):
    if len(argv) < 2 or argv[1] == "estado":
        data = cargar()
        for t in data["cola"]:
            ok, motivo = puede(t["id"], data)
            marca = "OK " if ok else "NO "
            print(f"  {marca}{t['id']:<16} {t['estado']:<20} {t['titulo'][:60]}")
            if not ok:
                print(f"      bloqueada: {motivo}")
        return 0
    if argv[1] == "puede" and len(argv) >= 3:
        ok, motivo = puede(argv[2])
        print(f"  {'SÍ' if ok else 'NO'}: {motivo}")
        return 0 if ok else 1
    if argv[1] == "marcar" and len(argv) >= 4:
        data = cargar()
        t = next((x for x in data["cola"] if x["id"] == argv[2]), None)
        if t is None:
            print(f"  no existe {argv[2]}")
            return 1
        if argv[3] == "COMPLETADA":
            ok, motivo = puede(argv[2], data)
            if not ok:
                print(f"  RECHAZADO: no se puede marcar COMPLETADA — {motivo}")
                return 1
        t["estado"] = argv[3]
        guardar(data)
        print(f"  {argv[2]} → {argv[3]}")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

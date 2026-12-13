"""Abasto Juliaca - Optimizador del problema de transporte.
Servidor local (solo librería estándar + numpy) que sirve la interfaz y resuelve el modelo.
Uso:  python app.py   ->  se abre http://127.0.0.1:8765 en el navegador."""
import json, os, sys, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import numpy as np
from transporte import (ErrorModelo, METODOS, validar, balancear, resolver, verificar_lp)

AQUI = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(AQUI, "static")
PUERTO = int(os.environ.get("PORT", "8765"))

def _celdas(s):
    return sorted([int(i), int(j)] for i, j in s)

def _num(v):
    return float(v) if isinstance(v, (int, float, np.floating, np.integer)) else v

def _mat(x):
    return [[_num(v) + 0.0 for v in fila] for fila in np.asarray(x, dtype=float)]

def _pasos(metodo, pasos):
    out = []
    for p in pasos:
        (i, j), q = p[0], p[1]
        paso = {"celda": [int(i), int(j)], "cantidad": float(q)}
        if metodo == "Vogel" and len(p) > 2:
            pf, pc = p[3]
            paso["penal_max"] = float(p[2])
            paso["pen_filas"] = {str(k): (None if v is None else float(v)) for k, v in pf.items()}
            paso["pen_cols"] = {str(k): (None if v is None else float(v)) for k, v in pc.items()}
        if metodo == "Russell" and len(p) > 2:
            paso["delta"] = float(p[2])
        out.append(paso)
    return out

def _hist(hist):
    res = []
    for h in hist:
        res.append({
            "it": h["it"], "x": _mat(h["x"]), "basica": _celdas(h["basic"]),
            "u": [float(v) for v in h["u"]], "v": [float(v) for v in h["v"]],
            "delta": _mat(h["delta"]), "Z": float(h["Z"]),
            "entra": list(map(int, h["entra"])) if h["entra"] else None,
            "ciclo": [list(map(int, c)) for c in h["ciclo"]] if h["ciclo"] else None,
            "theta": None if h["theta"] is None else float(h["theta"]),
            "sale": list(map(int, h["sale"])) if h["sale"] else None,
            "dmin": None if h.get("dmin") is None else float(h["dmin"]),
        })
    return res

def resolver_api(datos):
    costos = datos.get("costos"); oferta = datos.get("oferta"); demanda = datos.get("demanda")
    metodo = datos.get("metodo", "Vogel")
    if metodo not in METODOS:
        raise ErrorModelo(f"Método desconocido: {metodo}")
    try:
        validar(costos, oferta, demanda)
    except (ValueError, TypeError):
        raise ErrorModelo("Todos los datos deben ser números.")
    r = resolver(costos, oferta, demanda, metodo)
    c, a, b = r["c"], r["a"], r["b"]
    m0, n0 = len(oferta), len(demanda)
    ficticio = None
    if c.shape[0] > m0: ficticio = {"tipo": "origen", "indice": m0, "cantidad": float(a[m0])}
    if c.shape[1] > n0: ficticio = {"tipo": "destino", "indice": n0, "cantidad": float(b[n0])}
    comparacion = []
    for nom in METODOS:
        rr = r if nom == metodo else resolver(costos, oferta, demanda, nom)
        comparacion.append({"metodo": nom, "Z0": rr["Z0"], "iteraciones": len(rr["hist"]) - 1, "Z": rr["Z"]})
    try:
        zlp, xlp = verificar_lp(c, a, b)
        verif = {"disponible": True, "Z": float(zlp), "dif": float(abs(zlp - r["Z"])), "coincide": bool(abs(zlp - r["Z"]) < 1e-6)}
    except Exception as e:
        verif = {"disponible": False, "motivo": "scipy no instalado (pip install scipy)" if isinstance(e, ImportError) else str(e)}
    return {
        "info": r["info"], "ficticio": ficticio,
        "costos": _mat(c), "oferta": [float(v) for v in a], "demanda": [float(v) for v in b],
        "metodo": metodo, "pasos": _pasos(metodo, r["pasos"]),
        "x0": _mat(r["x0"]), "Z0": float(r["Z0"]), "x": _mat(r["x"]), "Z": float(r["Z"]),
        "hist": _hist(r["hist"]), "alternos": [list(map(int, k)) for k in r["alt"]],
        "comparacion": comparacion, "verificacion": verif,
    }

class Manejador(BaseHTTPRequestHandler):
    def _enviar(self, codigo, cuerpo, tipo="application/json; charset=utf-8"):
        datos = cuerpo if isinstance(cuerpo, bytes) else cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo); self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(datos)

    def do_GET(self):
        ruta = self.path.split("?")[0]
        if ruta in ("/", "/index.html"):
            with open(os.path.join(STATIC, "index.html"), "rb") as f:
                return self._enviar(200, f.read(), "text/html; charset=utf-8")
        if ruta == "/api/ejemplo":
            from datos_abasto import ORIGENES, DESTINOS, COSTOS, OFERTA, DEMANDA
            return self._enviar(200, json.dumps({"origenes": ORIGENES, "destinos": DESTINOS,
                "costos": COSTOS.tolist(), "oferta": OFERTA.tolist(), "demanda": DEMANDA.tolist()}))
        self._enviar(404, json.dumps({"error": "No encontrado"}))

    def do_POST(self):
        if self.path != "/api/resolver":
            return self._enviar(404, json.dumps({"error": "No encontrado"}))
        try:
            largo = int(self.headers.get("Content-Length", 0))
            datos = json.loads(self.rfile.read(largo) or b"{}")
            self._enviar(200, json.dumps(resolver_api(datos)))
        except ErrorModelo as e:
            self._enviar(400, json.dumps({"error": str(e)}))
        except (json.JSONDecodeError, KeyError, TypeError):
            self._enviar(400, json.dumps({"error": "Los datos enviados no tienen el formato esperado."}))
        except Exception as e:
            self._enviar(500, json.dumps({"error": f"Error interno: {e}"}))

    def log_message(self, *a):
        pass

def main():
    servidor = None
    for p in range(PUERTO, PUERTO + 20):
        try:
            servidor = ThreadingHTTPServer(("127.0.0.1", p), Manejador); break
        except OSError:
            continue
    if servidor is None:
        sys.exit("No se encontró un puerto libre.")
    url = f"http://127.0.0.1:{servidor.server_address[1]}"
    print(f"Abasto Juliaca activo en {url}  (Ctrl+C para cerrar)")
    if not os.environ.get("SIN_NAVEGADOR"):
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nCerrado.")

if __name__ == "__main__":
    main()

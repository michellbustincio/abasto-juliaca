"""Modelo de transporte: soluciones iniciales (NO, CM, Vogel, Russell) y optimización MODI."""
import numpy as np

class ErrorModelo(Exception):
    pass

def validar(costos, oferta, demanda):
    c = np.array(costos, dtype=float); a = np.array(oferta, dtype=float); b = np.array(demanda, dtype=float)
    if c.ndim != 2 or c.size == 0: raise ErrorModelo("La matriz de costos debe ser 2D y no vacía.")
    if c.shape != (len(a), len(b)): raise ErrorModelo("Dimensiones de costos, oferta y demanda no coinciden.")
    if np.isnan(c).any() or np.isnan(a).any() or np.isnan(b).any(): raise ErrorModelo("Hay valores no numéricos.")
    if (a < 0).any() or (b < 0).any(): raise ErrorModelo("Oferta y demanda no pueden ser negativas.")
    if (c < 0).any(): raise ErrorModelo("Los costos no pueden ser negativos.")
    if a.sum() == 0 or b.sum() == 0: raise ErrorModelo("Oferta o demanda total igual a cero.")
    return c, a, b

def balancear(c, a, b):
    """Agrega origen/destino ficticio (costo 0). Devuelve c, a, b, info."""
    sa, sb = a.sum(), b.sum()
    if abs(sa - sb) < 1e-9: return c, a, b, "balanceado"
    if sa > sb:
        c = np.hstack([c, np.zeros((c.shape[0], 1))]); b = np.append(b, sa - sb)
        return c, a, b, f"destino ficticio con demanda {sa-sb:g}"
    c = np.vstack([c, np.zeros((1, c.shape[1]))]); a = np.append(a, sb - sa)
    return c, a, b, f"origen ficticio con oferta {sb-sa:g}"

def _finalizar(x, basic, a, b):
    """Completa la base a m+n-1 celdas (degeneración) sin formar ciclos."""
    m, n = x.shape
    basic = set(basic)
    for i in range(m):
        for j in range(n):
            if len(basic) >= m + n - 1: return basic
            if (i, j) not in basic and not _hay_ciclo(basic | {(i, j)}, m, n):
                basic.add((i, j))
    return basic

def _hay_ciclo(celdas, m, n):
    # grafo bipartito: ciclo <=> el grafo tiene un ciclo (usa unión-búsqueda)
    parent = list(range(m + n))
    def f(u):
        while parent[u] != u:
            parent[u] = parent[parent[u]]; u = parent[u]
        return u
    for (i, j) in celdas:
        ri, rj = f(i), f(m + j)
        if ri == rj: return True
        parent[ri] = rj
    return False

def esquina_noroeste(c, a, b):
    a = a.copy(); b = b.copy(); m, n = c.shape
    x = np.zeros((m, n)); basic = set(); i = j = 0; pasos = []
    while i < m and j < n:
        q = min(a[i], b[j]); x[i, j] = q; basic.add((i, j)); pasos.append(((i, j), q))
        a[i] -= q; b[j] -= q
        if a[i] == 0 and b[j] == 0:
            # degeneración: se avanza solo en una dirección; la siguiente celda queda básica con 0
            if i < m - 1: i += 1
            else: j += 1
        elif a[i] == 0: i += 1
        else: j += 1
    return x, _finalizar(x, basic, a, b), pasos

def costo_minimo(c, a, b):
    a = a.copy(); b = b.copy(); m, n = c.shape
    x = np.zeros((m, n)); basic = set(); fa = set(range(m)); fb = set(range(n)); pasos = []
    while fa and fb:
        mejor = min(((c[i, j], -min(a[i], b[j]), i, j) for i in fa for j in fb))
        _, _, i, j = mejor; q = min(a[i], b[j])
        x[i, j] = q; basic.add((i, j)); pasos.append(((i, j), q))
        a[i] -= q; b[j] -= q
        if a[i] == 0 and (b[j] != 0 or len(fa) > 1): fa.discard(i)
        elif b[j] == 0: fb.discard(j)
        if a[i] == 0 and b[j] == 0 and i in fa: fa.discard(i)
    return x, _finalizar(x, basic, a, b), pasos

def vogel(c, a, b):
    a = a.copy(); b = b.copy(); m, n = c.shape
    x = np.zeros((m, n)); basic = set(); fa = set(range(m)); fb = set(range(n)); pasos = []
    while fa and fb:
        pf = {}; pc = {}
        for i in fa:
            v = sorted(c[i, j] for j in fb); pf[i] = v[1] - v[0] if len(v) > 1 else None
        for j in fb:
            v = sorted(c[i, j] for i in fa); pc[j] = v[1] - v[0] if len(v) > 1 else None
        cand = [(p if p is not None else -1, 'f', i) for i, p in pf.items()] + [(p if p is not None else -1, 'c', j) for j, p in pc.items()]
        pmax = max(p for p, _, _ in cand)
        # desempate: línea cuya celda de menor costo permita la mayor asignación
        best = None
        for p, t, k in cand:
            if p != pmax: continue
            if t == 'f': j = min(fb, key=lambda j: (c[k, j], -min(a[k], b[j]))); i = k
            else: i = min(fa, key=lambda i: (c[i, k], -min(a[i], b[k]))); j = k
            clave = (c[i, j], -min(a[i], b[j]))
            if best is None or -clave[1] > best[0] or (-clave[1] == best[0] and clave[0] < best[1]): best = (-clave[1], clave[0], i, j, t, k)
        _, _, i, j, _, _ = best
        pen = (dict(pf), dict(pc))
        q = min(a[i], b[j]); x[i, j] = q; basic.add((i, j)); pasos.append(((i, j), q, pmax, pen))
        a[i] -= q; b[j] -= q
        if a[i] == 0 and b[j] == 0:
            if len(fa) > 1: fa.discard(i)
            else: fb.discard(j)
        elif a[i] == 0: fa.discard(i)
        else: fb.discard(j)
    return x, _finalizar(x, basic, a, b), pasos

def russell(c, a, b):
    a = a.copy(); b = b.copy(); m, n = c.shape
    x = np.zeros((m, n)); basic = set(); fa = set(range(m)); fb = set(range(n)); pasos = []
    while fa and fb:
        u = {i: max(c[i, j] for j in fb) for i in fa}; v = {j: max(c[i, j] for i in fa) for j in fb}
        d = {(i, j): c[i, j] - u[i] - v[j] for i in fa for j in fb}
        i, j = min(d, key=lambda k: (d[k], -min(a[k[0]], b[k[1]])))
        q = min(a[i], b[j]); x[i, j] = q; basic.add((i, j)); pasos.append(((i, j), q, d[(i, j)]))
        a[i] -= q; b[j] -= q
        if a[i] == 0 and b[j] == 0:
            if len(fa) > 1: fa.discard(i)
            else: fb.discard(j)
        elif a[i] == 0: fa.discard(i)
        else: fb.discard(j)
    return x, _finalizar(x, basic, a, b), pasos

def potenciales(c, basic):
    m, n = c.shape; u = [None]*m; v = [None]*n; u[0] = 0.0; cambio = True
    while cambio:
        cambio = False
        for (i, j) in basic:
            if u[i] is not None and v[j] is None: v[j] = c[i, j] - u[i]; cambio = True
            elif v[j] is not None and u[i] is None: u[i] = c[i, j] - v[j]; cambio = True
    return np.array(u), np.array(v)

def _ciclo(basic, ent, m, n):
    """Ciclo cerrado (movimientos horizontales/verticales) que parte y termina en la celda entrante."""
    celdas = set(basic) | {ent}

    def dfs(ruta, horizontal):
        i, j = ruta[-1]
        if horizontal:
            candidatos = [(i, jj) for jj in range(n) if jj != j and (i, jj) in celdas]
        else:
            candidatos = [(ii, j) for ii in range(m) if ii != i and (ii, j) in celdas]
        for sig in candidatos:
            if sig == ent and len(ruta) >= 4:
                return ruta
            if sig in ruta:
                continue
            r = dfs(ruta + [sig], not horizontal)
            if r:
                return r
        return None

    return dfs([ent], True)

def modi(c, x, basic, max_iter=200):
    x = x.copy(); basic = set(basic); m, n = c.shape; hist = []
    for it in range(max_iter):
        u, v = potenciales(c, basic)
        delta = np.array([[c[i, j] - u[i] - v[j] for j in range(n)] for i in range(m)])
        Z = float((c * x).sum())
        nb = [(i, j) for i in range(m) for j in range(n) if (i, j) not in basic]
        neg = [(delta[i, j], (i, j)) for (i, j) in nb if delta[i, j] < -1e-9]
        h = dict(it=it, x=x.copy(), basic=set(basic), u=u, v=v, delta=delta, Z=Z, entra=None, ciclo=None, theta=None, sale=None)
        if not neg:
            hist.append(h); alt = [(i, j) for (i, j) in nb if abs(delta[i, j]) < 1e-9]
            return x, basic, hist, alt
        d, ent = min(neg); ciclo = _ciclo(basic, ent, m, n)
        if ciclo is None: raise ErrorModelo("No se pudo construir el ciclo cerrado.")
        neg_cells = [ciclo[k] for k in range(1, len(ciclo), 2)]
        theta = min(x[i, j] for (i, j) in neg_cells)
        sale = min([k for k in neg_cells if x[k] == theta])
        for k, (i, j) in enumerate(ciclo): x[i, j] += theta if k % 2 == 0 else -theta
        basic.add(ent); basic.discard(sale)
        h.update(entra=ent, ciclo=ciclo, theta=theta, sale=sale, dmin=d); hist.append(h)
    raise ErrorModelo("MODI no convergió.")

def verificar_lp(c, a, b):
    from scipy.optimize import linprog
    m, n = c.shape; A = []; r = []
    for i in range(m):
        row = np.zeros(m*n); row[i*n:(i+1)*n] = 1; A.append(row); r.append(a[i])
    for j in range(n):
        row = np.zeros(m*n); row[j::n] = 1; A.append(row); r.append(b[j])
    res = linprog(c.flatten(), A_eq=np.array(A), b_eq=np.array(r), bounds=(0, None), method="highs")
    return res.fun, res.x.reshape(m, n)

METODOS = {"Esquina noroeste": esquina_noroeste, "Costo mínimo": costo_minimo, "Vogel": vogel, "Russell": russell}

def resolver(costos, oferta, demanda, metodo="Vogel"):
    c0, a0, b0 = validar(costos, oferta, demanda)
    c, a, b, info = balancear(c0, a0, b0)
    x0, basic0, pasos = METODOS[metodo](c, a, b)
    xf, basicf, hist, alt = modi(c, x0, basic0)
    return dict(c=c, a=a, b=b, info=info, x0=x0, Z0=float((c*x0).sum()), pasos=pasos, x=xf, Z=float((c*xf).sum()), hist=hist, alt=alt)

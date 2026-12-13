"""Pruebas: los 4 métodos + MODI deben igualar al solver de programación lineal."""
import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from transporte import METODOS, ErrorModelo, balancear, resolver, validar, verificar_lp

class PruebasTransporte(unittest.TestCase):
    def test_aleatorios_contra_linprog(self):
        rng = np.random.default_rng(7)
        for _ in range(300):
            m, n = rng.integers(2, 7), rng.integers(2, 8)
            c = rng.integers(1, 30, (m, n)).astype(float)
            a = rng.integers(0, 60, m).astype(float); b = rng.integers(0, 60, n).astype(float)
            if a.sum() == 0 or b.sum() == 0: continue
            cb, ab, bb, _ = balancear(c, a, b)
            z, _ = verificar_lp(cb, ab, bb)
            for nombre in METODOS:
                r = resolver(c, a, b, nombre)
                self.assertAlmostEqual(r["Z"], z, places=6, msg=f"{nombre} {m}x{n}")
                self.assertTrue(np.allclose(r["x"].sum(1), r["a"]) and np.allclose(r["x"].sum(0), r["b"]))
                self.assertGreaterEqual(r["x"].min(), -1e-9)

    def test_degenerado(self):
        c = [[4, 6, 8], [5, 3, 7]]; r = resolver(c, [20, 30], [20, 10, 20], "Esquina noroeste")
        self.assertEqual(len(r["hist"][0]["basic"]), 4)

    def test_validacion(self):
        for malo in ([[1, 2, 3]], [[-1, 2]], [[1, float("nan")]]):
            with self.assertRaises(ErrorModelo): validar(malo, [5], [2, 3])
        with self.assertRaises(ErrorModelo): validar([[1, 2]], [0], [0, 0])

if __name__ == "__main__":
    unittest.main(verbosity=2)

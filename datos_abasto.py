"""Datos del ejemplo: Papa Negra Andina, t por semana. Flete: MTC. Tramo urbano y cantidades: supuestos."""
import numpy as np

ORIGENES = ["Arequipa", "Lima", "Cusco", "Tacna", "Desaguadero", "Altiplano (Cabana-Lampa)"]
DESTINOS = ["Santa Bárbara", "Túpac Amaru", "Las Mercedes", "Manco Cápac", "Santa Catalina", "Cerro Colorado", "Mayorista"]

# 1) Flete interprovincial hasta Juliaca (S/ por t), DS 022-2025-MTC, Anexo II. Tacna y Altiplano: aproximados.
FLETE = np.array([111.42, 407.87, 136.44, 201.89, 151.44, 12.71])
# 2) Tramo urbano: km desde el ingreso a Juliaca de cada origen hasta cada mercado x tarifa urbana
KM_URBANO = np.array([
    [4, 6, 3, 5, 7, 2, 3],   # Arequipa
    [4, 6, 3, 5, 7, 2, 3],   # Lima (misma ruta que Arequipa)
    [5, 3, 6, 4, 2, 8, 7],   # Cusco
    [3, 5, 2, 6, 4, 7, 5],   # Tacna
    [3, 5, 4, 2, 6, 5, 4],   # Desaguadero
    [6, 4, 7, 3, 5, 2, 6]], dtype=float)  # Altiplano
TARIFA_URBANA = 3.0
# 3) Transbordo (S/ por t): mercados con acceso restringido para camiones grandes (filas 0-3)
TRANSBORDO = np.zeros((6, 7))
TRANSBORDO[:4, 0] = 10   # Santa Bárbara
TRANSBORDO[:4, 3] = 10   # Manco Cápac
TRANSBORDO[:4, 4] = 6    # Santa Catalina

COSTOS = np.round(FLETE[:, None] + KM_URBANO * TARIFA_URBANA + TRANSBORDO, 2)
OFERTA = np.array([29, 11, 25, 10, 25, 72], dtype=float)           # t/semana
DEMANDA = np.array([39, 26, 20, 23, 21, 15, 28], dtype=float)    # t/semana

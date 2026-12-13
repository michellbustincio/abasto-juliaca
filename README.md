# Abasto Juliaca · Optimizador del problema de transporte

Aplicación del proyecto de *Métodos de Optimización*. Decide cuántas toneladas debe recibir cada
mercado de Juliaca desde cada proveedor para minimizar el costo de transporte. Resuelve problemas
balanceados y no balanceados con cuatro métodos de solución inicial y optimiza con MODI.

## Requisitos
- Python 3.9 o superior
- `pip install numpy scipy`  (scipy es opcional: solo la pestaña "Verificación" lo usa)

## Cómo ejecutar
```
python app.py
```
Se abre el navegador en http://127.0.0.1:8765 (si el puerto está ocupado usa el siguiente).
Para cerrar, presiona Ctrl+C en la terminal. No necesita internet.

## Cómo usar
1. **Configura:** número de orígenes y destinos (hasta 12) y método inicial.
2. **Ingresa los datos:** costo por tonelada en cada celda, oferta (derecha) y demanda (abajo).
   Puedes cargar el ejemplo de mercados de Juliaca, importar un CSV («Descargar plantilla CSV»)
   o escribir a mano. Si oferta ≠ demanda, la aplicación agrega sola un origen o destino ficticio de costo 0.
3. **Resolver.** Antes se validan los datos: celdas vacías, texto, negativos, nombres repetidos
   o totales en cero se marcan en rojo con un mensaje.
4. **Resultados:** Resumen, Mapa de flujos, Solución inicial paso a paso, Iteraciones MODI
   (potenciales u y v, costos de oportunidad Δ, ciclo cerrado, θ), Plan óptimo (descargable en CSV),
   Comparar métodos y Verificación contra programación lineal (SciPy/HiGHS).

## Métodos (`transporte.py`)
| Función | Método |
|---|---|
| `esquina_noroeste` | Esquina noroeste |
| `costo_minimo` | Costo mínimo |
| `vogel` | Aproximación de Vogel |
| `russell` | Russell (Δij = cij − ui − vj, con ui y vj los máximos de fila y columna) |
| `modi` | ui + vj = cij; Δij = cij − (ui + vj); óptimo si todo Δ ≥ 0 |

Maneja degeneración (completa la base a m + n − 1 celdas sin ciclos) y detecta óptimos alternos (Δ = 0).

## Estructura
```
app.py                       servidor local y API (/api/resolver)
transporte.py                algoritmos (sin interfaz)
datos_abasto.py              datos del ejemplo (supuestos)
static/index.html            interfaz gráfica
tests/                       300 problemas aleatorios contra programación lineal
ejemplo_mercados_juliaca.csv ejemplo para probar la importación
```
Pruebas: `python tests/test_transporte.py`

## Sobre los datos
El botón de ejemplo carga Papa Negra Andina. La carpeta `datos/` tiene un CSV por producto (usa «Importar CSV»).
Flete interprovincial: DS 022-2025-MTC (Tacna y Altiplano son aproximaciones). Volumen total ajustado a la
población de San Román. Tramo urbano y reparto por origen y mercado: **supuestos**.

# Taller 1 · Despacho de generación con red de transmisión

**Instancia** Equipo B – Energía  
**Autor** Patricio Pizarro  
**Modalidad** Individual, autorizada por el profesor  
**Asignatura** Investigación de Operaciones · Doctorado en Ingeniería, consorcio UV–UTA

El taller formula un flujo a costo mínimo y determina el despacho de las cuatro centrales que abastecen 475 MWh. El cuaderno responde las cinco preguntas del enunciado y reproduce los cálculos de factibilidad, optimalidad y sensibilidad.

## Cómo ejecutar

Necesitas Git y Python 3.12. Para probar desde un clon nuevo, ejecuta estos comandos en la carpeta donde quieras guardarlo.

```
git clone https://github.com/patriciopizarromanzano/patriciopizarro_taller1.git
cd patriciopizarro_taller1
```

Si ya tienes un clon, abre la terminal en la carpeta que contiene `requirements.txt` y `modelo.py`. Elige el bloque de tu sistema operativo.

### Windows PowerShell

Ejecuta los comandos uno por uno desde la raíz del clon. Se llama directamente a los ejecutables del entorno virtual.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe modelo.py
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\jupyter-execute.exe cuaderno.ipynb
$LASTEXITCODE
```

La variable `PYTHONUTF8` permite que el ejecutor lea el cuaderno en UTF-8 en esa sesión de PowerShell. Un código de salida `0` indica que el cuaderno terminó correctamente.

### Linux y macOS

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python modelo.py
.venv/bin/jupyter-execute cuaderno.ipynb
```

El modelo utiliza HiGHS a través del paquete `highspy` y regenera los dos CSV en `resultados/`. El costo óptimo esperado es **17.769.500 CLP**. GitHub permite consultar las respuestas y los resultados guardados al abrir `cuaderno.ipynb`.

## Archivos

| Ruta | Contenido |
|---|---|
| `datos/nodos.csv` | Generación disponible, barras de tránsito y demanda. |
| `datos/arcos.csv` | Costos, capacidades y cotas inferiores de los arcos. |
| `modelo.py` | Lectura de datos, formulación en Pyomo, resolución y exportación. |
| `resultados/solucion.csv` | Flujos, costos, holguras y duales de capacidad de los once arcos originales. |
| `resultados/duales.csv` | Duales de los balances de los nodos originales y precios marginales de demanda. |
| `cuaderno.ipynb` | Formulación, verificaciones y respuestas a las cinco preguntas. |
| `requirements.txt` | Dependencias directas en las versiones usadas para verificar la entrega. |

Los CSV de `datos/` se conservan tal como fueron entregados. El nodo fuente y sus arcos virtuales se construyen en memoria a partir de los datos.

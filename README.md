# Taller 1 · Despacho de generación con red de transmisión

**Instancia** Equipo B – Energía  
**Autor** Patricio Pizarro  
**Modalidad** Individual, autorizada por el profesor  
**Asignatura** Investigación de Operaciones · Doctorado en Ingeniería, consorcio UV–UTA

El taller formula un flujo a costo mínimo y determina el despacho de las cuatro centrales que abastecen 475 MWh. El cuaderno responde las cinco preguntas del enunciado y reproduce los cálculos de factibilidad, optimalidad y sensibilidad.

## Cómo ejecutar

Desde la raíz de un clon del repositorio, con Python 3.12 disponible, crea un entorno virtual.

```sh
python -m venv .venv
```

Actívalo con `source .venv/bin/activate` en Linux o macOS. En Windows PowerShell, usa `.\.venv\Scripts\Activate.ps1`. Luego ejecuta estos comandos.

```sh
python -m pip install -r requirements.txt
python modelo.py
jupyter execute cuaderno.ipynb
```
### Ejecución del cuaderno en Windows

Después de instalar las dependencias, ejecuta el cuaderno en PowerShell con UTF-8 habilitado.

```powershell
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\jupyter-execute.exe cuaderno.ipynb
```

El modelo utiliza HiGHS a través del paquete `highspy` y regenera los dos CSV en `resultados/`. El comando `jupyter execute` verifica la ejecución de todo el cuaderno. El costo óptimo esperado es **17.769.500 CLP**. Si prefieres revisar sus celdas en una interfaz de Jupyter, abre `cuaderno.ipynb` con el entorno virtual como kernel.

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

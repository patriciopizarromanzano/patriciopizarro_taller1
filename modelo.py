"""Despacho de costo mínimo en la red del Equipo B."""
import argparse
import csv
from dataclasses import dataclass
from math import inf, isfinite
from pathlib import Path

import pyomo.environ as pyo
from pyomo.contrib.appsi.base import TerminationCondition
from pyomo.contrib.appsi.solvers import Highs

RAIZ = Path(__file__).resolve().parent
FUENTE = "__fuente__"
TOL = 1e-7


@dataclass(frozen=True)
class Nodo:
    descripcion: str
    q: float
    tipo: str


@dataclass(frozen=True)
class Arco:
    costo: float
    minimo: float
    maximo: float
    tipo: str


@dataclass(frozen=True)
class Red:
    nodos: dict[str, Nodo]
    arcos: dict[tuple[str, str], Arco]

    @property
    def generadores(self):
        return [i for i, nodo in self.nodos.items() if nodo.tipo == "generador"]

    @property
    def demandas(self):
        return [i for i, nodo in self.nodos.items() if nodo.tipo == "demanda"]


def leer_filas(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo, delimiter=";"))


def leer_red(carpeta):
    """Conserva los datos fuente y agrega arcos virtuales en memoria."""
    filas_nodos = leer_filas(carpeta / "nodos.csv")
    nodos = {
        fila["nodo"]: Nodo(fila["descripcion"], float(fila["flujo_exogeno_MWh"]), fila["tipo"])
        for fila in filas_nodos
    }
    if len(nodos) != len(filas_nodos) or FUENTE in nodos:
        raise ValueError("Los identificadores de nodo deben ser únicos y distintos de la fuente.")
    if any(not isfinite(n.q) or
           (n.tipo == "generador" and n.q < 0) or
           (n.tipo == "demanda" and n.q > 0) or
           (n.tipo not in {"generador", "demanda"} and n.q != 0)
           for n in nodos.values()):
        raise ValueError("El signo del flujo exógeno no coincide con el tipo de nodo.")

    arcos = {}
    for fila in leer_filas(carpeta / "arcos.csv"):
        i, j = fila["origen"], fila["destino"]
        if i not in nodos or j not in nodos or i == j or (i, j) in arcos:
            raise ValueError(f"Arco inválido o duplicado: {i} → {j}.")
        costo, minimo, maximo = (float(fila[c]) for c in
                                 ("costo_peso_por_MWh", "cap_min_MWh", "cap_max_MWh"))
        if not all(map(isfinite, (costo, minimo, maximo))) or not 0 <= minimo <= maximo:
            raise ValueError(f"Costo o cotas inválidos en el arco {i} → {j}.")
        tipo = "inyección" if nodos[i].tipo == "generador" else "línea"
        arcos[i, j] = Arco(costo, minimo, maximo, tipo)

    arcos.update({(FUENTE, i): Arco(0.0, 0.0, n.q, "virtual")
                  for i, n in nodos.items() if n.tipo == "generador"})
    return Red(nodos, arcos)


def construir_modelo(red):
    m = pyo.ConcreteModel()
    m.N = pyo.Set(initialize=list(red.nodos))
    m.A = pyo.Set(dimen=2, initialize=list(red.arcos))
    m.x = pyo.Var(m.A, domain=pyo.NonNegativeReals)

    salientes = {i: [a for a in red.arcos if a[0] == i] for i in red.nodos}
    entrantes = {i: [a for a in red.arcos if a[1] == i] for i in red.nodos}
    m.neto = pyo.Expression(
        m.N,
        rule=lambda m, i: sum(m.x[a] for a in salientes[i])
        - sum(m.x[a] for a in entrantes[i]),
    )
    m.balance = pyo.Constraint(
        m.N, rule=lambda m, i: m.neto[i] == min(0, red.nodos[i].q)
    )
    m.minimo = pyo.Constraint(m.A, rule=lambda m, i, j: m.x[i, j] >= red.arcos[i, j].minimo)
    m.maximo = pyo.Constraint(m.A, rule=lambda m, i, j: m.x[i, j] <= red.arcos[i, j].maximo)
    m.costo = pyo.Expression(expr=sum(red.arcos[a].costo * m.x[a] for a in red.arcos))
    m.objetivo = pyo.Objective(expr=m.costo, sense=pyo.minimize)
    return m


def optimizar(m):
    solver = Highs()
    solver.config.load_solution = False
    solver.highs_options["solver"] = "simplex"
    resultado = solver.solve(m)
    return solver, resultado


def resolver(m):
    solver, resultado = optimizar(m)
    if resultado.termination_condition != TerminationCondition.optimal:
        raise RuntimeError(f"HiGHS terminó con estado {resultado.termination_condition}.")
    solver.load_vars()
    return solver.get_duals()


def filas_solucion(red, flujo, dual_capacidad):
    return [
        {
            "origen": i, "destino": j, "tipo": a.tipo, "flujo_MWh": flujo[i, j],
            "cota_inferior_MWh": a.minimo, "capacidad_MWh": a.maximo,
            "holgura_MWh": a.maximo - flujo[i, j], "costo_CLP_por_MWh": a.costo,
            "costo_CLP": a.costo * flujo[i, j],
            "dual_capacidad_CLP_por_MWh": dual_capacidad[i, j],
        }
        for (i, j), a in red.arcos.items() if a.tipo != "virtual"
    ]


def filas_duales(red, dual_balance):
    return [
        {"nodo": i, "tipo": n.tipo, "dual_balance_CLP_por_MWh": dual_balance[i],
         "precio_demanda_CLP_por_MWh": -dual_balance[i] if i in red.demandas else ""}
        for i, n in red.nodos.items()
    ]


def verificar_factibilidad(red, flujo):
    """Verifica cotas y los balances en los nodos originales y en la fuente."""
    for a, arco in red.arcos.items():
        if not arco.minimo - TOL <= flujo[a] <= arco.maximo + TOL:
            raise ValueError(f"Flujo fuera de cotas en {a}.")
    rhs = {i: min(0, n.q) for i, n in red.nodos.items()}
    rhs[FUENTE] = -sum(rhs.values())
    filas = []
    for i, q in rhs.items():
        salidas = sum(x for (origen, _), x in flujo.items() if origen == i)
        entradas = sum(x for (_, destino), x in flujo.items() if destino == i)
        residuo = salidas - entradas - q
        if abs(residuo) > TOL:
            raise ValueError(f"Balance incumplido en {i}: residuo {residuo} MWh.")
        filas.append({"nodo": i, "salidas_MWh": salidas, "entradas_MWh": entradas,
                      "q_modelo_MWh": q, "residuo_MWh": residuo})
    return filas


def sensibilidad(red, costo_base, pendiente, *, nodo=None, arco=None):
    """Extremos de la recta de soporte del dual, con una perturbación a la vez."""
    if (nodo is None) == (arco is None):
        raise ValueError("Seleccione exactamente un nodo de demanda o un arco.")
    m = construir_modelo(red)
    base = -red.nodos[nodo].q if nodo is not None else red.arcos[arco].maximo
    inferior = 0 if nodo is not None else red.arcos[arco].minimo
    m.delta = pyo.Var(bounds=(inferior - base, None))
    if nodo is not None:
        m.balance[nodo].set_value(m.neto[nodo] == -base - m.delta)
    else:
        m.maximo[arco].set_value(m.x[arco] <= base + m.delta)
    # La recta es una cota inferior de la función valor por dualidad.
    m.misma_pendiente = pyo.Constraint(expr=m.costo == costo_base + pendiente * m.delta)
    m.objetivo.set_value(m.delta)
    extremos = []
    for sentido in (pyo.minimize, pyo.maximize):
        m.objetivo.sense = sentido
        solver, resultado = optimizar(m)
        if resultado.termination_condition == TerminationCondition.unbounded:
            extremos.append(inf if sentido == pyo.maximize else -inf)
        elif resultado.termination_condition == TerminationCondition.optimal:
            solver.load_vars()
            extremos.append(pyo.value(m.delta))
        else:
            raise RuntimeError(f"Error de sensibilidad: {resultado.termination_condition}.")
    return tuple(extremos)


def escribir_csv(ruta, filas):
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0]), delimiter=";")
        escritor.writeheader()
        escritor.writerows(filas)


def ejecutar(datos=RAIZ / "datos", resultados=RAIZ / "resultados"):
    red = leer_red(datos)
    m = construir_modelo(red)
    duales = resolver(m)
    flujo = {a: pyo.value(m.x[a]) for a in red.arcos}
    dual_balance = {i: duales[m.balance[i]] for i in red.nodos}
    dual_capacidad = {a: duales[m.maximo[a]] for a in red.arcos}
    balances = verificar_factibilidad(red, flujo)
    resultados.mkdir(parents=True, exist_ok=True)
    escribir_csv(resultados / "solucion.csv", filas_solucion(red, flujo, dual_capacidad))
    escribir_csv(resultados / "duales.csv", filas_duales(red, dual_balance))
    return red, flujo, pyo.value(m.costo), dual_balance, dual_capacidad, balances


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--datos", type=Path, default=RAIZ / "datos")
    cli.add_argument("--resultados", type=Path, default=RAIZ / "resultados")
    args = cli.parse_args()
    _, _, costo, _, _, _ = ejecutar(args.datos, args.resultados)
    print(f"Costo óptimo: {costo:,.2f} CLP")

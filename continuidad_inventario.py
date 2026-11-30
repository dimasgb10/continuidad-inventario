"""Compara existencias finales e iniciales de dos días calendario consecutivos.

Cada CSV contiene una sola fecha y las columnas fecha, deposito, producto y cantidad.
Usa UTF-8, fechas AAAA-MM-DD y cantidades sin separadores de miles. Se admite
punto o coma decimal. Los identificadores se leen como texto y conservan sus ceros
iniciales. La comparación distingue mayúsculas de minúsculas.

El informe sale por la salida estándar. Una clave repetida requiere revisión:
sus cantidades no se suman. Un depósito o producto ausente conserva su saldo vacío.
"""

import argparse
import csv
import re
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal, localcontext

COLUMNAS = ("fecha", "deposito", "producto", "cantidad")
SEPARADORES = {"coma": ",", "punto-y-coma": ";", "tab": "\t"}


def leer_corte(ruta, separador):
    """Devuelve la fecha del corte y los saldos con todas sus ocurrencias."""
    fecha_corte = None
    saldos = defaultdict(list)
    with open(ruta, encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo, delimiter=separador, strict=True)
        campos = lector.fieldnames or []
        if len(campos) != len(set(campos)) or not set(COLUMNAS).issubset(campos):
            raise ValueError(f"{ruta}: se requieren encabezados únicos y {', '.join(COLUMNAS)}")
        for fila in lector:
            lugar = f"{ruta}, línea {lector.line_num}"
            if None in fila or any(valor is None for valor in fila.values()):
                raise ValueError(f"{lugar}: el número de campos difiere del encabezado")
            texto_fecha, deposito, producto, texto_cantidad = (fila[c].strip() for c in COLUMNAS)
            try:
                fecha = date.fromisoformat(texto_fecha)
            except ValueError as error:
                raise ValueError(f"{lugar}: fecha inválida, usa AAAA-MM-DD") from error
            if fecha.isoformat() != texto_fecha:
                raise ValueError(f"{lugar}: usa el formato AAAA-MM-DD")
            if fecha_corte is not None and fecha_corte != fecha:
                raise ValueError(f"{lugar}: el archivo contiene más de una fecha")
            fecha_corte = fecha
            if not deposito or not producto:
                raise ValueError(f"{lugar}: falta depósito o producto")
            if not re.fullmatch(r"[+-]?[0-9]+(?:[.,][0-9]+)?", texto_cantidad):
                raise ValueError(f"{lugar}: cantidad inválida")
            saldos[deposito, producto].append(Decimal(texto_cantidad.replace(",", ".")))
    if fecha_corte is None:
        raise ValueError(f"{ruta}: el corte está vacío y no se puede verificar su fecha")
    return fecha_corte, saldos


def diferencia(actual, anterior):
    """Resta dos cantidades decimales sin redondear dígitos significativos."""
    with localcontext() as contexto:
        escala = min(actual.as_tuple().exponent, anterior.as_tuple().exponent)
        contexto.prec = max(actual.adjusted(), anterior.adjusted()) - escala + 2
        return format(actual - anterior, "f")


def texto_csv(valor):
    """Conserva como texto los identificadores que una hoja podría evaluar como fórmulas."""
    return "'" + valor if valor.startswith(("=", "+", "-", "@")) else valor


def comparar(finales, iniciales):
    for deposito, producto in sorted(finales.keys() | iniciales.keys()):
        cierre = finales.get((deposito, producto), [])
        apertura = iniciales.get((deposito, producto), [])
        cambio = ""
        if len(cierre) > 1 or len(apertura) > 1:
            estado = "clave duplicada"
        elif not cierre:
            estado = "solo en apertura"
        elif not apertura:
            estado = "solo en cierre"
        else:
            cambio = diferencia(apertura[0], cierre[0])
            estado = "continuidad" if cierre[0] == apertura[0] else "diferencia"
        saldo_final = format(cierre[0], "f") if len(cierre) == 1 else ""
        saldo_inicial = format(apertura[0], "f") if len(apertura) == 1 else ""
        yield (texto_csv(deposito), texto_csv(producto), estado, saldo_final, saldo_inicial,
               cambio, len(cierre), len(apertura))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cierre", help="CSV con el saldo final del día anterior")
    parser.add_argument("apertura", help="CSV con el saldo inicial del día actual")
    parser.add_argument("--separador", choices=SEPARADORES, default="coma", help="delimitador de ambos CSV y de la salida")
    args = parser.parse_args()
    separador = SEPARADORES[args.separador]
    try:
        anterior, finales = leer_corte(args.cierre, separador)
        actual, iniciales = leer_corte(args.apertura, separador)
        if (actual - anterior).days != 1:
            raise ValueError("la apertura debe corresponder al día calendario siguiente al cierre")
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        parser.exit(2, f"Error: {error}\n")
    salida = csv.writer(sys.stdout, delimiter=separador, lineterminator="\n")
    salida.writerow(("fecha_cierre", "fecha_apertura", "deposito", "producto", "estado",
                     "saldo_final", "saldo_inicial", "diferencia", "filas_cierre", "filas_apertura"))
    for fila in comparar(finales, iniciales):
        salida.writerow((anterior, actual, *fila))


if __name__ == "__main__":
    main()

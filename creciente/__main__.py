"""python -m creciente descargar | cargar | analizar | exportar | todo"""

import argparse

from .config import ESCENARIO, MARGEN, MARGENES


def analizar() -> None:
    """Corre los pasos en orden. Cada .sql deja listo lo que necesita el siguiente."""
    from .base import conectar, correr_sql
    from .rutas import calcular_acceso, medir_sensibilidad

    con = conectar()
    for archivo in ("02_territorio.sql", "03_recurrencia.sql", "04_lugares.sql", "05_vias.sql", "06_cruces.sql"):
        correr_sql(con, archivo)
    calcular_acceso(con, [ESCENARIO])
    correr_sql(con, "07_resultados.sql", escenario=ESCENARIO, margen=MARGEN)
    medir_sensibilidad(con, ESCENARIO, MARGENES)
    correr_sql(con, "08_consultas.sql")


def main() -> None:
    opciones = argparse.ArgumentParser(prog="creciente", description="Hasta dónde llegó el agua en el Valle del Cauca")
    opciones.add_argument("paso", choices=["descargar", "cargar", "analizar", "exportar", "todo"])
    paso = opciones.parse_args().paso
    if paso in ("descargar", "todo"):
        from .fuentes import descargar

        descargar()
    if paso in ("cargar", "todo"):
        from .cargar import cargar

        cargar()
    if paso in ("analizar", "todo"):
        analizar()
    if paso in ("exportar", "todo"):
        from .exportar import exportar

        exportar()


if __name__ == "__main__":
    main()

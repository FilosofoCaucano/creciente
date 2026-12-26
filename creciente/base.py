"""Conexión a PostGIS y ejecución de los archivos .sql del proyecto."""

import time
from collections.abc import Iterable

import psycopg

from .config import BASE, RAIZ


def conectar() -> psycopg.Connection:
    con = psycopg.connect(BASE, autocommit=True, options="-c search_path=creciente,public")
    con.add_notice_handler(lambda _: None)
    return con


def correr_sql(con: psycopg.Connection, archivo: str, **variables: int) -> None:
    """Corre un .sql completo. Los :nombre del archivo se reemplazan por números, nunca por texto."""
    texto = (RAIZ / "sql" / archivo).read_text(encoding="utf-8")
    for nombre, valor in variables.items():
        texto = texto.replace(f":{nombre}", str(int(valor)))
    inicio = time.perf_counter()
    con.execute(texto)
    print(f"{archivo}: {time.perf_counter() - inicio:.1f} s")


def copiar(con: psycopg.Connection, destino: str, filas: Iterable[tuple]) -> int:
    n = 0
    with con.cursor().copy(f"copy {destino} from stdin") as copia:
        for fila in filas:
            copia.write_row(fila)
            n += 1
    print(f"{destino.split('(')[0].strip()}: {n:,} filas")
    return n

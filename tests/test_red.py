"""La red comprimida que usa la página. El archivo de ejemplo también lo lee tests/pagina.test.mjs."""

import gzip
import json
from pathlib import Path

EJEMPLO = Path(__file__).parent / "red_de_juguete.bin.gz"
RESPUESTAS = EJEMPLO.with_name("red_de_juguete.json")


def test_lo_que_se_escribe_es_lo_que_lee_la_pagina(valle, en_grados, tmp_path):
    """Si cambia el formato, este falla: hay que rehacer el ejemplo (borrarlo y correr otra vez) y mirar red.js."""
    from creciente.exportar import exportar_red

    exportar_red(valle, tmp_path / "red.bin.gz")
    respuestas = {n: {"en": en_grados(x, 1_100), "minutos": m} for n, x, m in [
        ("orilla", 1_000, [8.0, 22.0]), ("agua", 4_500, [4.5, None]), ("hospital", 9_000, [0, 0])]}
    if not EJEMPLO.exists():
        EJEMPLO.write_bytes((tmp_path / "red.bin.gz").read_bytes())
        RESPUESTAS.write_text(json.dumps(respuestas, indent=1) + "\n", encoding="utf-8", newline="\n")
    assert gzip.decompress((tmp_path / "red.bin.gz").read_bytes()) == gzip.decompress(EJEMPLO.read_bytes())

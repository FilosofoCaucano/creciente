"""Abre la página en un navegador de verdad y la usa como la usaría una persona.

python tests/navegador.py http://localhost:8080/ [canal]
"""

import sys

from playwright.sync_api import Page, expect, sync_playwright

QUIETO = "window.creciente?.mapa?.loaded() && !window.creciente.mapa.isMoving()"


def abrir(navegador, url: str, ancho: int = 1280, alto: int = 800) -> tuple[Page, list[str]]:
    pagina, errores = navegador.new_page(viewport={"width": ancho, "height": alto}), []
    pagina.on("pageerror", lambda e: errores.append(str(e)))
    pagina.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
    pagina.goto(url)
    pagina.wait_for_function(QUIETO, timeout=60_000)
    return pagina, errores


def probar(navegador, base: str) -> None:
    # Un punto a la orilla del río en Tuluá que se inundó dos veces y se queda sin camino.
    pagina, errores = abrir(navegador, f"{base}?lang=es&punto=-76.24,4.085")
    expect(pagina.locator("#aqui")).to_contain_text("Aquí llegó el agua en 1988 y 2011.", timeout=60_000)
    expect(pagina.locator("#aqui")).to_contain_text("Hospital Rubén Cruz Vélez, Tuluá")
    expect(pagina.locator("#aqui")).to_contain_text("no habría camino en carro")

    # Cambia de idioma sin perder lo que estaba viendo, y queda en la dirección.
    pagina.get_by_role("button", name="EN", exact=True).click()
    expect(pagina.locator("#aqui")).to_contain_text("The water reached here in 1988 and 2011.")
    assert "lang=en" in pagina.url and "punto=" in pagina.url
    pagina.get_by_role("button", name="Clear the point").click()
    expect(pagina.locator("#aqui")).to_be_hidden()

    # Pestañas con el teclado, municipio y escenario.
    pagina.get_by_role("tab", name="How far it reached").focus()
    pagina.keyboard.press("ArrowRight")
    expect(pagina.locator("#vista-viaje")).to_be_visible()
    pagina.get_by_label("Municipality").select_option("76364")
    expect(pagina.locator("#resumen-viaje")).to_contain_text("28,000 people")
    pagina.get_by_role("button", name="A normal day").click()
    expect(pagina.locator("#resumen-viaje")).to_contain_text("The average is")
    pagina.get_by_role("button", name="How it was made").click()
    expect(pagina.get_by_role("dialog")).to_be_visible()
    pagina.keyboard.press("Escape")
    expect(pagina.get_by_role("dialog")).to_be_hidden()
    assert not errores, errores
    pagina.close()

    # Un punto que cambia de hospital: el camino de siempre queda bajo el agua.
    pagina, errores = abrir(navegador, f"{base}?lang=pt&vista=viaje&punto=-75.965,4.738")
    expect(pagina.locator("#aqui .agua")).to_contain_text("Hospital San Juan de Dios de Cartago", timeout=60_000)
    assert not errores, errores
    pagina.close()

    # En una ventana mediana los créditos no tapan la leyenda.
    pagina, errores = abrir(navegador, f"{base}?lang=en", 960, 540)
    leyenda, creditos = (pagina.locator(s).bounding_box() for s in ("#leyenda", ".maplibregl-ctrl-attrib"))
    assert leyenda["y"] + leyenda["height"] <= creditos["y"] or leyenda["x"] + leyenda["width"] <= creditos["x"]
    pagina.close()

    # En un celular nada se sale de la pantalla.
    pagina, errores = abrir(navegador, f"{base}?lang=pt", 360, 740)
    assert pagina.evaluate("document.documentElement.scrollWidth") <= 360
    assert not errores, errores
    pagina.close()


if __name__ == "__main__":
    with sync_playwright() as p:
        navegador = p.chromium.launch(channel=sys.argv[2] if len(sys.argv) > 2 else None,
                                      args=["--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        probar(navegador, sys.argv[1])
        navegador.close()
    print("La página funciona.")

import json
import os
import re

import requests
from bs4 import BeautifulSoup


def descargar_libros(n):
    if type(n) is not int or n < 1 or n > 100:
        raise ValueError("La cantidad debe ser un entero entre 1 y 100.")

    pagina = requests.get("https://www.gutenberg.org/browse/scores/top", timeout=30)
    pagina.raise_for_status()
    soup = BeautifulSoup(pagina.content, "html.parser")
    apartado = soup.find(id="books-last1")
    if apartado is None or apartado.find_next("ol") is None:
        raise ValueError("No se encontró la lista de libros en Gutenberg.")
    enlaces = apartado.find_next("ol").find_all("a")
    if len(enlaces) < n:
        raise ValueError("La página no contiene suficientes libros.")

    os.makedirs("libros", exist_ok=True)
    os.makedirs("resultados", exist_ok=True)

    # estos resultados dejan de ser validos al iniciar otra descarga.
    for nombre in ["libros.json", "pesos.json", "matriz.json"]:
        ruta = os.path.join("resultados", nombre)
        if os.path.exists(ruta):
            os.remove(ruta)

    titulos = []
    libros = []
    for enlace in enlaces[:n]:
        numero = enlace["href"].split("/")[-1]
        titulo = enlace.get_text().split(" by ")[0]
        titulo = re.sub(r"\s*\(\d+\)$", "", titulo).strip()
        libro = requests.get(
            f"https://www.gutenberg.org/ebooks/{numero}.txt.utf-8", timeout=60
        )
        libro.raise_for_status()
        if "text/plain" not in libro.headers.get("Content-Type", ""):
            raise ValueError(f"Gutenberg no devolvió un TXT para: {titulo}")

        # el numero evita nombres repetidos y caracteres invalidos en windows.
        ruta = f"libros/{numero}.txt"
        with open(ruta, "w", encoding="utf-8") as archivo:
            archivo.write(libro.content.decode("utf-8-sig"))
        libros.append({"id": numero, "titulo": titulo, "archivo": ruta})
        titulos.append(titulo)

    # solo se confirma la lista cuando se descargaron los primeros n libros.
    with open("resultados/libros.json", "w", encoding="utf-8") as archivo:
        json.dump(libros, archivo, ensure_ascii=False, indent=2)
    return titulos


if __name__ == "__main__":
    try:
        cantidad = int(input("Cantidad de libros (1 a 100): "))
        for titulo in descargar_libros(cantidad):
            print(titulo)
    except (ValueError, OSError, requests.RequestException) as error:
        print("No se completó la descarga:", error)

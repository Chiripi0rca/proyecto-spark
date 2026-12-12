import json
import os


# lee los libros de la ultima descarga para llenar las listas de la pagina
def listar_libros():
    if not os.path.exists("resultados/libros.json"):
        return []
    with open("resultados/libros.json", encoding="utf-8") as archivo:
        return json.load(archivo)


# revisa los numeros antes de buscar palabras o recomendaciones
def validar_consulta(indice, cantidad, libros):
    if type(indice) is not int or indice < 0 or indice >= len(libros):
        raise ValueError("Selecciona uno de los libros descargados.")
    if type(cantidad) is not int or cantidad < 1:
        raise ValueError("La cantidad debe ser un entero mayor que cero.")


# sirve para ordenar una pareja usando su segundo valor, que es el peso o similitud
def segundo_valor(elemento):
    return elemento[1]


# busca las palabras de mayor peso sin volver a usar spark
def obtener_palabras(indice, cantidad):
    if not os.path.exists("resultados/pesos.json"):
        raise ValueError("Primero calcula la matriz.")
    with open("resultados/pesos.json", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    validar_consulta(indice, cantidad, datos["libros"])

    # ordena las palabras de mayor a menor peso y toma la cantidad pedida
    pesos = datos["pesos"][indice]
    ordenadas = sorted(pesos.items(), key=segundo_valor, reverse=True)
    palabras = []
    for palabra, peso in ordenadas[:cantidad]:
        palabras.append(palabra)
    return palabras


# busca los libros mas parecidos leyendo la matriz que ya guardamos
def recomendar_libros(indice, cantidad):
    if not os.path.exists("resultados/matriz.json"):
        raise ValueError("Primero calcula la matriz.")
    with open("resultados/matriz.json", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    libros = datos["libros"]
    validar_consulta(indice, cantidad, libros)
    if cantidad > len(libros) - 1:
        raise ValueError(f"Puedes pedir como máximo {len(libros) - 1} recomendaciones.")

    # guarda las posiciones y similitudes de los otros libros
    opciones = []
    for posicion, similitud in enumerate(datos["matriz"][indice]):
        if posicion != indice:
            opciones.append((posicion, similitud))
    opciones = sorted(opciones, key=segundo_valor, reverse=True)

    recomendaciones = []
    for posicion, similitud in opciones[:cantidad]:
        recomendaciones.append(libros[posicion]["titulo"])
    return recomendaciones

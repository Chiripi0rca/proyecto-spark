import os

import requests
from flask import Flask, jsonify, render_template, request

from descargar_libros import descargar_libros
from calcular_matriz import calcular_matriz
from consultar_libros import listar_libros, obtener_palabras, recomendar_libros


# usa las carpetas del proyecto aunque abramos el programa desde otra ubicacion
os.chdir(os.path.dirname(os.path.abspath(__file__)))
# spark trabaja en esta misma computadora
os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
app = Flask(__name__)


# comprueba que javascript haya enviado un objeto json
def leer_datos():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        raise ValueError("Envía los datos en formato JSON.")
    return datos


# abre el html de la pagina principal
@app.get("/")
def inicio():
    return render_template("index.html")


# devuelve los libros y avisa si ya se pueden consultar los resultados
@app.get("/api/libros")
def libros():
    calculado = os.path.exists("resultados/pesos.json") and os.path.exists("resultados/matriz.json")
    return jsonify(libros=listar_libros(), calculado=calculado)


# recibe la cantidad del formulario y llama a la descarga
@app.post("/api/descargar")
def descargar():
    datos = leer_datos()
    titulos = descargar_libros(datos.get("cantidad"))
    return jsonify(titulos=titulos, mensaje="Descarga completada. Ahora calcula la matriz.")


# calcula los pesos y la matriz cuando se presiona el segundo boton
@app.post("/api/calcular")
def calcular():
    matriz = calcular_matriz()
    return jsonify(mensaje="Pesos y matriz guardados. Ya puedes consultar los resultados.",
                   cantidad=len(matriz))


# devuelve las palabras del libro seleccionado
@app.post("/api/palabras")
def palabras():
    datos = leer_datos()
    resultado = obtener_palabras(datos.get("indice"), datos.get("cantidad"))
    return jsonify(palabras=resultado)


# devuelve los titulos recomendados para el libro seleccionado
@app.post("/api/recomendar")
def recomendar():
    datos = leer_datos()
    resultado = recomendar_libros(datos.get("indice"), datos.get("cantidad"))
    return jsonify(recomendaciones=resultado)


# estos errores se muestran en la pagina sin cerrar el servidor
@app.errorhandler(ValueError)
def error_datos(error):
    return jsonify(error=str(error)), 400


@app.errorhandler(requests.RequestException)
def error_descarga(error):
    return jsonify(error="No se pudo completar la descarga desde Gutenberg. Revisa tu conexión e inténtalo de nuevo."), 502


@app.errorhandler(LookupError)
def error_stopwords(error):
    return jsonify(error="Faltan las stopwords. Ejecuta: python -m nltk.downloader stopwords"), 500


@app.errorhandler(OSError)
def error_archivos(error):
    app.logger.exception("error al abrir o guardar archivos")
    return jsonify(error="No se pudo abrir o guardar un archivo. Revisa la terminal y las carpetas del proyecto."), 500


@app.errorhandler(500)
def error_servidor(error):
    return jsonify(error="No se pudo terminar la operación. Revisa el error en la terminal; si fue al calcular, comprueba Java y PySpark."), 500


if __name__ == "__main__":
    # atiende una peticion a la vez para no descargar y calcular al mismo tiempo
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=False)

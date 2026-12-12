import json
import os
import string
import sys

from nltk.corpus import stopwords
from pyspark.ml.feature import CountVectorizer, IDF, Normalizer
from pyspark.sql import SparkSession


# esta funcion recibe dos libros y calcula que tanto se parecen
def calcular_similitud(par):
    libro_a, libro_b = par
    # como los vectores ya estan normalizados, este producto da la similitud coseno
    valor = float(libro_a.normalizado.dot(libro_b.normalizado))
    # evita que por redondeo el resultado salga del rango de 0 a 1
    valor = max(0.0, min(1.0, valor))
    return libro_a.indice, libro_b.indice, valor


# esta funcion prepara los textos, calcula los pesos y guarda la matriz
def calcular_matriz():
    # revisa que ya exista la lista de libros descargados
    if not os.path.exists("resultados/libros.json"):
        raise ValueError("Primero completa la descarga de los libros.")
    # lee los titulos y las rutas de los archivos de la ultima descarga
    with open("resultados/libros.json", encoding="utf-8") as archivo:
        libros = json.load(archivo)
    # necesitamos al menos dos libros para hacer la comparacion
    if len(libros) < 2:
        raise ValueError("Descarga al menos dos libros para comparar.")

    # obtiene las palabras comunes en ingles que vamos a quitar, como the y and
    palabras_vacias = set(stopwords.words("english"))
    # prepara la lista de signos que se van a borrar del texto
    tabla = str.maketrans("", "", string.punctuation)
    datos = []
    # aqui guardamos las palabras de todos los libros sin repetirlas
    vocabulario_total = set()

    # recorre los libros y le asigna un numero a cada uno, empezando en 0
    for indice, libro in enumerate(libros):
        # abre el texto, lo pasa a minusculas y quita los signos
        with open(libro["archivo"], encoding="utf-8") as archivo:
            texto = archivo.read().lower().translate(tabla)
        palabras = []
        # separa el texto en palabras y conserva las que no son stopwords
        for palabra in texto.split():
            if palabra not in palabras_vacias:
                palabras.append(palabra)
        if not palabras:
            raise ValueError(f"El libro no tiene palabras útiles: {libro['titulo']}")
        # guarda el numero del libro junto con sus palabras
        datos.append((indice, palabras))
        vocabulario_total.update(palabras)

    # le indica a spark que use el mismo python con el que abrimos este programa
    os.environ["PYSPARK_PYTHON"] = sys.executable
    # inicia spark en esta computadora con dos hilos de trabajo
    spark = SparkSession.builder.master("local[2]").appName("Libros").getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    try:
        # crea una tabla de spark con el numero y las palabras de cada libro
        documentos = spark.createDataFrame(datos, ["indice", "palabras"])

        # cuenta cuantas veces aparece cada palabra en cada libro
        contador = CountVectorizer(
            inputCol="palabras", outputCol="frecuencias",
            vocabSize=len(vocabulario_total)
        )
        modelo = contador.fit(documentos)
        frecuencias = modelo.transform(documentos)

        # calcula los pesos tf-idf: las palabras presentes en muchos libros pesan menos
        idf = IDF(inputCol="frecuencias", outputCol="pesos")
        pesos = idf.fit(frecuencias).transform(frecuencias)
        # divide cada vector entre su longitud para poder calcular el coseno
        normalizador = Normalizer(inputCol="pesos", outputCol="normalizado", p=2.0)
        # conserva los vectores en memoria porque los vamos a usar varias veces
        vectores = normalizador.transform(pesos).cache()

        # toma el numero del libro y su vector para trabajar con ellos en spark
        rdd = vectores.select("indice", "normalizado").rdd
        # cartesian arma las parejas de libros, map las compara y collect trae los resultados
        similitudes = rdd.cartesian(rdd).map(calcular_similitud).collect()
        # crea una matriz de ceros con una fila y una columna por libro
        matriz = []
        for libro in libros:
            matriz.append([0.0] * len(libros))
        # coloca cada similitud en la fila y columna de los libros comparados
        for i, j, valor in similitudes:
            matriz[i][j] = valor

        # guarda las palabras con sus pesos para usarlas despues en el paso 3
        pesos_guardados = []
        vocabulario = modelo.vocabulary
        # mantiene el mismo orden de libros que usamos en la matriz
        for fila in vectores.orderBy("indice").collect():
            palabras_pesos = {}
            # junta la posicion de cada palabra con su peso
            for posicion, valor in zip(fila.pesos.indices, fila.pesos.values):
                # solo guarda palabras con peso mayor que cero
                if valor > 0:
                    palabra = vocabulario[int(posicion)]
                    palabras_pesos[palabra] = float(valor)
            pesos_guardados.append(palabras_pesos)

        # escribe los pesos en un archivo para consultarlos sin volver a calcular
        with open("resultados/pesos.json", "w", encoding="utf-8") as archivo:
            json.dump({"libros": libros, "pesos": pesos_guardados}, archivo,
                      ensure_ascii=False, indent=2, allow_nan=False)
        # guarda la matriz junto con la lista de libros para saber a quien pertenece cada fila
        with open("resultados/matriz.json", "w", encoding="utf-8") as archivo:
            json.dump({"libros": libros, "matriz": matriz}, archivo,
                      ensure_ascii=False, indent=2, allow_nan=False)
        return matriz
    finally:
        # cierra spark al terminar, incluso si hubo un error durante el calculo
        spark.stop()


# esto se ejecuta al abrir este archivo desde la terminal, no al importarlo
if __name__ == "__main__":
    try:
        calcular_matriz()
        print("Pesos y matriz guardados en la carpeta resultados.")
    # muestra el error si faltan libros, archivos o las stopwords de nltk
    except (ValueError, OSError, LookupError) as error:
        print("No se pudo calcular la matriz:", error)

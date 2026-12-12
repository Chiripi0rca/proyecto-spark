let libros = [];
let calculado = false;
let ocupado = true;

// busca un elemento del html por su id para no repetir document.getelementbyid
function elemento(id) {
    return document.getElementById(id);
}

// muestra avisos o errores usando el mismo espacio de la pagina
function mostrarMensaje(texto, error = false) {
    elemento("mensaje").textContent = texto;
    elemento("mensaje").classList.toggle("error", error);
}

// bloquea las acciones mientras se esta trabajando o faltan resultados
function actualizarBotones() {
    elemento("btn-descargar").disabled = ocupado;
    elemento("btn-calcular").disabled = ocupado || libros.length < 2;
    elemento("btn-palabras").disabled = ocupado || !calculado;
    elemento("btn-recomendar").disabled = ocupado || !calculado;
    for (const id of ["cantidad-libros", "cantidad-palabras", "cantidad-recomendaciones"]) {
        elemento(id).disabled = ocupado;
    }
    for (const id of ["libro-palabras", "libro-recomendar"]) {
        elemento(id).disabled = ocupado || libros.length === 0;
    }
    elemento("cantidad-recomendaciones").max = Math.max(1, libros.length - 1);
}

// llena una lista con texto, sin interpretar los titulos como codigo html
function mostrarLista(id, textos) {
    const lista = elemento(id);
    lista.replaceChildren();
    for (const texto of textos) {
        const item = document.createElement("li");
        item.textContent = texto;
        lista.appendChild(item);
    }
}

// manda la peticion al servidor y lee su respuesta
async function pedir(ruta, datos) {
    const opciones = {};
    if (datos !== undefined) {
        opciones.method = "POST";
        opciones.headers = {"Content-Type": "application/json"};
        opciones.body = JSON.stringify(datos);
    }
    const respuesta = await fetch(ruta, opciones);
    const resultado = await respuesta.json();
    if (!respuesta.ok) {
        throw new Error(resultado.error || "No se pudo completar la operación.");
    }
    return resultado;
}

// obtiene los libros y llena los dos desplegables en el mismo orden que la matriz
async function cargarLibros() {
    const datos = await pedir("/api/libros");
    libros = datos.libros;
    calculado = datos.calculado;
    for (const id of ["libro-palabras", "libro-recomendar"]) {
        const select = elemento(id);
        const anterior = select.value;
        select.replaceChildren();
        for (let i = 0; i < libros.length; i++) {
            const opcion = document.createElement("option");
            opcion.value = i;
            opcion.textContent = libros[i].titulo;
            select.appendChild(opcion);
        }
        if (anterior !== "" && Number(anterior) < libros.length) {
            select.value = anterior;
        }
    }
    const titulos = [];
    for (const libro of libros) {
        titulos.push(libro.titulo);
    }
    mostrarLista("lista-libros", titulos);
}

// revisa que la entrada sea un entero positivo
function cantidad(id) {
    const numero = Number(elemento(id).value);
    if (!Number.isInteger(numero) || numero < 1) {
        throw new Error("Escribe una cantidad entera mayor que cero.");
    }
    return numero;
}

// ejecuta una accion y siempre desbloquea los botones al terminar
async function ejecutar(accion, espera) {
    if (ocupado) return;
    ocupado = true;
    actualizarBotones();
    mostrarMensaje(espera);
    try {
        await accion();
    } catch (error) {
        mostrarMensaje(error.message, true);
    } finally {
        ocupado = false;
        actualizarBotones();
    }
}

// descarga y actualiza la lista aunque haya fallado parte de la operacion
async function descargar() {
    const numero = cantidad("cantidad-libros");
    mostrarLista("lista-palabras", []);
    mostrarLista("lista-recomendaciones", []);
    try {
        const datos = await pedir("/api/descargar", {cantidad: numero});
        mostrarMensaje(datos.mensaje);
    } finally {
        await cargarLibros();
    }
}

async function calcular() {
    const datos = await pedir("/api/calcular", {});
    await cargarLibros();
    mostrarMensaje(datos.mensaje);
}

async function consultarPalabras() {
    mostrarLista("lista-palabras", []);
    const datos = await pedir("/api/palabras", {
        indice: Number(elemento("libro-palabras").value),
        cantidad: cantidad("cantidad-palabras")
    });
    mostrarLista("lista-palabras", datos.palabras);
    if (datos.palabras.length === 0) {
        mostrarMensaje("Este libro no tiene palabras con peso positivo en este conjunto.");
    } else {
        mostrarMensaje("Se muestran " + datos.palabras.length + " palabras, de mayor a menor peso.");
    }
}

async function consultarRecomendaciones() {
    mostrarLista("lista-recomendaciones", []);
    const datos = await pedir("/api/recomendar", {
        indice: Number(elemento("libro-recomendar").value),
        cantidad: cantidad("cantidad-recomendaciones")
    });
    mostrarLista("lista-recomendaciones", datos.recomendaciones);
    mostrarMensaje("Recomendaciones listas, de mayor a menor similitud.");
}

// conecta los formularios y el boton con las funciones de arriba
elemento("form-descargar").addEventListener("submit", function (evento) {
    evento.preventDefault();
    ejecutar(descargar, "Descargando libros. Espera a que termine...");
});
elemento("btn-calcular").addEventListener("click", function () {
    ejecutar(calcular, "Calculando con Spark. Este paso puede tardar...");
});
elemento("form-palabras").addEventListener("submit", function (evento) {
    evento.preventDefault();
    ejecutar(consultarPalabras, "Buscando palabras...");
});
elemento("form-recomendar").addEventListener("submit", function (evento) {
    evento.preventDefault();
    ejecutar(consultarRecomendaciones, "Buscando recomendaciones...");
});

// al abrir la pagina recupera los libros y resultados de sesiones anteriores
async function iniciar() {
    try {
        await cargarLibros();
        mostrarMensaje(calculado ? "Resultados disponibles para consultar." : "Descarga libros y calcula la matriz para comenzar.");
    } catch (error) {
        mostrarMensaje("No se pudo conectar con el servidor. Comprueba que app.py siga abierto.", true);
    } finally {
        ocupado = false;
        actualizarBotones();
    }
}
iniciar();

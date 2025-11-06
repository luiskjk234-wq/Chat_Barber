from flask import Flask, request, jsonify
import json
from datetime import datetime

app = Flask(__name__)

ADMIN = "584144103855"  # Número sin @c.us
ARCHIVO_CITAS = "citas.json"
LOG = "log.txt"

HORAS_DISPONIBLES = [
    "8:30 a.m.", "9:00 a.m.", "9:30 a.m.", "10:00 a.m.",
    "10:30 a.m.", "11:00 a.m.", "11:30 a.m.", "12:00 p.m.",
    "12:30 p.m.", "1:00 p.m.", "1:30 p.m.", "2:00 p.m.",
    "2:30 p.m.", "3:00 p.m.", "3:30 p.m.", "4:00 p.m.",
    "4:30 p.m.", "5:00 p.m.", "5:30 p.m.", "6:00 p.m.",
    "6:30 p.m.", "7:00 p.m.", "7:30 p.m.", "8:00 p.m.",
    "8:30 p.m."
]

@app.route('/respuesta', methods=['POST'])
def responder():
    data = request.get_json()
    mensaje = data.get('mensaje', '').strip()
    numero_completo = data.get('numero', '').strip()
    numero = numero_completo.replace("@c.us", "").replace("+", "")
    mensaje_limpio = mensaje.lower()

    print(f"📨 Mensaje recibido de {numero}: {mensaje}")

    if not mensaje:
        return jsonify("🤖 Escribe algo para que pueda ayudarte.")

    if numero == ADMIN:
        if mensaje_limpio in ["ver citas", "ver agenda"]:
            respuesta = ver_citas()
        elif mensaje_limpio == "ver citas de hoy":
            respuesta = ver_citas(fecha=datetime.now().strftime("%Y-%m-%d"))
        elif mensaje_limpio in ["limpiar citas", "borrar citas"]:
            respuesta = limpiar_citas()
        elif mensaje_limpio == "cancelar todas":
            respuesta = cancelar_todas()
        elif mensaje_limpio == "ver estadísticas":
            respuesta = estadisticas()
        elif mensaje_limpio.startswith("cancelar"):
            respuesta = cancelar_cita(mensaje)
        else:
            respuesta = responder_menu(mensaje_limpio)
    else:
        nombre, hora, servicio = interpretar_cita(mensaje)
        if nombre and hora:
            exito = guardar_cita(nombre, hora, servicio)
            if exito:
                respuesta = f"✅ Cita agendada para *{nombre}* a las *{hora}*.\n🧾 Servicio: *{servicio}*"
            else:
                respuesta = f"⚠️ La hora *{hora}* ya está ocupada. Elige otra disponible."
        else:
            respuesta = responder_menu(mensaje_limpio)

    registrar_log(numero, mensaje, respuesta)
    return jsonify(respuesta)

def interpretar_cita(mensaje):
    partes = mensaje.split(",")
    if len(partes) >= 2:
        nombre = partes[0].strip().title()
        hora = partes[1].strip()
        servicio = partes[2].strip().title() if len(partes) >= 3 else "Corte"
        if hora in HORAS_DISPONIBLES:
            return nombre, hora, servicio
    return None, None, None

def guardar_cita(nombre, hora, servicio):
    fecha = datetime.now().strftime("%Y-%m-%d")
    nueva_cita = {
        "nombre": nombre,
        "hora": hora,
        "fecha": fecha,
        "servicio": servicio
    }
    try:
        with open(ARCHIVO_CITAS, "r", encoding="utf-8") as f:
            citas = json.load(f)
    except:
        citas = []

    for c in citas:
        if c["fecha"] == fecha and c["hora"] == hora:
            return False

    citas.append(nueva_cita)
    with open(ARCHIVO_CITAS, "w", encoding="utf-8") as f:
        json.dump(citas, f, indent=2, ensure_ascii=False)
    return True

def ver_citas(fecha=None):
    try:
        with open(ARCHIVO_CITAS, "r", encoding="utf-8") as f:
            citas = json.load(f)
        if not citas:
            return "📭 No hay citas agendadas aún."
        texto = "📅 *Citas agendadas:*\n"
        for c in citas:
            if fecha and c["fecha"] != fecha:
                continue
            texto += f"- {c['nombre']} a las {c['hora']} ({c['fecha']}) — {c['servicio']}\n"
        return texto if texto != "📅 *Citas agendadas:*\n" else "📭 No hay citas para hoy."
    except:
        return "⚠️ No se pudo leer la agenda."

def limpiar_citas():
    with open(ARCHIVO_CITAS, "w", encoding="utf-8") as f:
        json.dump([], f)
    return "🧹 Citas eliminadas correctamente."

def cancelar_todas():
    try:
        with open(ARCHIVO_CITAS, "r", encoding="utf-8") as f:
            citas = json.load(f)
        if not citas:
            return "📭 No hay citas que cancelar."
    except:
        return "⚠️ No se pudo acceder a la agenda."

    with open(ARCHIVO_CITAS, "w", encoding="utf-8") as f:
        json.dump([], f)
    return "❌ Todas las citas han sido canceladas."

def cancelar_cita(mensaje):
    partes = mensaje.replace("cancelar", "", 1).split(",")
    if len(partes) < 2:
        return "⚠️ Escribe: *cancelar Nombre, hora*"
    nombre = partes[0].strip().title()
    hora = partes[1].strip()
    fecha = datetime.now().strftime("%Y-%m-%d")

    try:
        with open(ARCHIVO_CITAS, "r", encoding="utf-8") as f:
            citas = json.load(f)
    except:
        return "⚠️ No se pudo acceder a la agenda."

    nuevas = [c for c in citas if not (c["nombre"] == nombre and c["hora"] == hora and c["fecha"] == fecha)]

    if len(nuevas) == len(citas):
        return "⚠️ No se encontró esa cita para cancelar."

    with open(ARCHIVO_CITAS, "w", encoding="utf-8") as f:
        json.dump(nuevas, f, indent=2, ensure_ascii=False)

    return f"❌ Cita de *{nombre}* a las *{hora}* cancelada."

def estadisticas():
    try:
        with open(ARCHIVO_CITAS, "r", encoding="utf-8") as f:
            citas = json.load(f)
        total = len(citas)
        por_fecha = {}
        for c in citas:
            por_fecha[c["fecha"]] = por_fecha.get(c["fecha"], 0) + 1
        texto = f"📊 *Estadísticas:*\nTotal de citas: {total}\n"
        for fecha, cantidad in por_fecha.items():
            texto += f"- {fecha}: {cantidad} cita(s)\n"
        return texto
    except:
        return "⚠️ No se pudo calcular estadísticas."

def responder_menu(mensaje):
    if mensaje in ["hola", "buenas", "buenos días", "buenas tardes"]:
        return (
            "👋 ¡Hola! Bienvenido a *Gómez Barber La Joya* 💈\n"
            "¿En qué puedo ayudarte hoy?\n\n"
            "📋 Escribe una opción:\n"
            "1️⃣ Ver servicios\n"
            "2️⃣ Reservar cita\n"
            "3️⃣ Promociones\n"
            "4️⃣ Horarios\n"
            "5️⃣ Ubicación"
        )
    elif mensaje in ["1", "servicios"]:
        return (
            "💈 *Nuestros servicios:*\n"
            "- Corte Fade\n- Corte + barba\n- Diseño de cejas\n- Recortes escolares\n\n"
            "Escribe: *Tu nombre, hora, servicio*"
        )
    elif mensaje in ["2", "reservar", "cita"]:
        return (
            "📆 Para reservar tu cita, escribe:\n"
            "*Nombre, hora, servicio*\nEjemplo: *Luis, 4:30 p.m., Corte + barba*"
        )
    elif mensaje in ["3", "promociones", "promo"]:
        return (
            "🎉 *Promoción del día:*\nCorte + barba por *$150 MXN* 💸\nVálido hasta las 7:00 p.m."
        )
    elif mensaje in ["4", "horarios", "horario"]:
        return "🕒 *Horario:* Lunes a Domingo, 8:30 a.m. a 9:00 p.m."
    elif mensaje in ["5", "ubicación", "dónde están"]:
        return "📍 *Ubicación:* Calz. de Tlalpan 5063, La Joya, CDMX. Frente a Converse 🚇"
    return "🤖 No entendí tu mensaje. Escribe una opción del menú: 1-Servicios, 2-Reservar, 3-Promos, 4-Horarios, 5-Ubicación"

def registrar_log(numero, mensaje, respuesta):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now()} | {numero} | {mensaje} | {respuesta}\n")

if __name__ == '__main__':
    app.run(debug=True)









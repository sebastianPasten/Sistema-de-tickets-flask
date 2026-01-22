from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

# -------------------------
# Configuración de Flask
# -------------------------
app = Flask(__name__)
app.secret_key = "clave_super_secreta"

# -------------------------
# Base de datos
# -------------------------
def get_db():
    # check_same_thread=False permite que varios hilos accedan a la DB en desarrollo
    return sqlite3.connect("tickets.db", check_same_thread=False)

def crear_tabla_tickets():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rut TEXT NOT NULL,
                descripcion TEXT NOT NULL,
                tipo TEXT NOT NULL,
                fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP,
                estado TEXT DEFAULT 'Pendiente'
            )
        """)
        conn.commit()

def crear_tabla_usuarios():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)
        conn.commit()

# Crear tablas al iniciar
crear_tabla_tickets()
crear_tabla_usuarios()

# -------------------------
# Rutas de usuarios
# -------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        rut = request.form["rut"]
        password = request.form["password"]
        hash_password = generate_password_hash(password)

        try:
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO usuarios (usuario, password) VALUES (?, ?)",
                    (rut, hash_password)
                )
                conn.commit()

            # Después de registrarse, redirigir al login
            flash("Usuario creado correctamente. Inicia sesión.", "success")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("El usuario ya existe", "error")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        rut = request.form["rut"]
        password = request.form["password"]

        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM usuarios WHERE usuario = ?",
                (rut,)
            )
            user = cursor.fetchone()

        if user and check_password_hash(user[2], password):
            session["usuario"] = rut
            flash("Bienvenido, " + rut, "success")
            return redirect(url_for("index"))
        else:
            flash("❌ Credenciales no coinciden", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada", "info")
    return redirect(url_for("login"))

# -------------------------
# Rutas de tickets
# -------------------------
@app.route("/")
def index():
    if "usuario" not in session:
        return redirect(url_for("login"))

    filtro = request.args.get("estado")
    with get_db() as conn:
        cursor = conn.cursor()
        if filtro == "pendiente":
            cursor.execute("""
                SELECT * FROM tickets
                WHERE estado = 'Pendiente'
                ORDER BY fecha_creacion DESC
            """)
        else:
            cursor.execute("""
                SELECT * FROM tickets
                ORDER BY fecha_creacion DESC
            """)
        tickets = cursor.fetchall()

    return render_template("tickets.html", tickets=tickets, usuario=session["usuario"])


@app.route("/crear", methods=["POST"])
def crear_ticket():
    if "usuario" not in session:
        return redirect(url_for("login"))

    rut = request.form["rut"]
    tipo = request.form["tipo"]
    descripcion = request.form["descripcion"]

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tickets (rut, descripcion, tipo) VALUES (?, ?, ?)",
            (rut, descripcion, tipo)
        )
        conn.commit()

    flash("Ticket creado correctamente", "success")
    return redirect(url_for("index"))


@app.route("/resolver/<int:id>")
def resolver_ticket(id):
    if "usuario" not in session:
        return redirect(url_for("login"))

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE tickets SET estado = 'Resuelto' WHERE id = ?",
            (id,)
        )
        conn.commit()
    flash("Ticket resuelto", "success")
    return redirect(url_for("index"))


@app.route("/eliminar/<int:id>")
def eliminar_ticket(id):
    if "usuario" not in session:
        return redirect(url_for("login"))

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM tickets WHERE id = ?",
            (id,)
        )
        conn.commit()
    flash("Ticket eliminado", "info")
    return redirect(url_for("index"))

# -------------------------
# Ejecutar servidor
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)
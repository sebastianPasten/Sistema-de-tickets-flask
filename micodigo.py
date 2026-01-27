from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
app.secret_key = "clave_super_secreta"

# -------------------------
# Base de datos
# -------------------------
def get_db():
    return sqlite3.connect("tickets.db", check_same_thread=False)

def crear_tablas():

    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)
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
    

crear_tablas()

def hacer_admin(rut):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE usuarios SET rol='admin' WHERE usuario=?",
            (rut,)
        )
        conn.commit()
        print(f"✅ {rut} ahora es ADMIN")

hacer_admin("19620515-2")


# -------------------------
# RUTA INICIAL
# -------------------------
@app.route("/")
def home():
    return redirect(url_for("login"))

# -------------------------
# AUTENTICACIÓN
# -------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if "usuario" in session:
        return redirect(url_for("tickets"))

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
            session["rol"] = user[3]   # 👈 ESTA PARTE ESTÁ BIEN
            flash(f"Bienvenido, {rut}", "success")
            return redirect(url_for("tickets"))
        else:
            flash("❌ Credenciales incorrectas", "error")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        rut = request.form["rut"]
        password = generate_password_hash(request.form["password"])

        try:
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO usuarios (usuario, password) VALUES (?, ?)",
                    (rut, password)
                )
                conn.commit()

            flash("Usuario creado, inicia sesión", "success")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("El usuario ya existe", "error")

    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada", "info")
    return redirect(url_for("login"))

# -------------------------
# TICKETS (APP REAL)
# -------------------------

@app.route("/usuario")
def panel_usuario():
    if "usuario" not in session or session["rol"] != "usuario":
        return redirect(url_for("login"))

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM tickets
            WHERE rut = ?
            ORDER BY fecha_creacion DESC
        """, (session["usuario"],))
        tickets = cursor.fetchall()

    return render_template(
        "usuario.html",
        tickets=tickets,
        usuario=session["usuario"]
    )

@app.route("/admin")
def panel_admin():
    if "usuario" not in session or session["rol"] != "admin":
        return redirect(url_for("login"))

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM tickets
            ORDER BY fecha_creacion DESC
        """)
        tickets = cursor.fetchall()

    return render_template(
        "admin.html",
        tickets=tickets,
        usuario=session["usuario"]
    )

@app.route("/tickets")
def tickets():
    if "usuario" not in session:
        return redirect(url_for("login"))

    with get_db() as conn:
        cursor = conn.cursor()

        # ADMIN: puede buscar por RUT
        if session["rol"] == "admin":
            rut_busqueda = request.args.get("rut")

            if rut_busqueda:
                cursor.execute("""
                    SELECT * FROM tickets
                    WHERE rut = ?
                    ORDER BY fecha_creacion DESC
                """, (rut_busqueda,))
            else:
                cursor.execute("""
                    SELECT * FROM tickets
                    ORDER BY fecha_creacion DESC
                """)
        else:
            # USUARIO NORMAL: solo ve sus tickets
            cursor.execute("""
                SELECT * FROM tickets
                WHERE rut = ?
                ORDER BY fecha_creacion DESC
            """, (session["usuario"],))

        tickets = cursor.fetchall()

    return render_template(
        "tickets.html",
        tickets=tickets,
        usuario=session["usuario"],
        rol=session["rol"]
    )
@app.route("/crear", methods=["POST"])
def crear_ticket():
    if "usuario" not in session:
        return redirect(url_for("login"))

    # Si es admin, puede elegir el RUT
    if session["rol"] == "admin":
        rut = request.form["rut"]
    else:
        # Usuario normal: SIEMPRE su propio RUT
        rut = session["usuario"]

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tickets (rut, descripcion, tipo) VALUES (?, ?, ?)",
            (
                rut,
                request.form["descripcion"],
                request.form["tipo"]
            )
        )
        conn.commit()

    flash("Ticket creado", "success")
    return redirect(url_for("tickets"))


@app.route("/resolver/<int:id>")
def resolver_ticket(id):
    if "usuario" not in session or session["rol"] != "admin":
        flash("Acción no permitida", "error")
        return redirect(url_for("tickets"))

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE tickets SET estado='Resuelto' WHERE id=?",
            (id,)
        )
        conn.commit()

    flash("Ticket resuelto", "success")
    return redirect(url_for("tickets"))


@app.route("/eliminar/<int:id>")
def eliminar_ticket(id):
    if "usuario" not in session or session["rol"] != "admin":
        flash("Acción no permitida", "error")
        return redirect(url_for("tickets"))

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tickets WHERE id=?", (id,))
        conn.commit()

    flash("Ticket eliminado", "info")
    return redirect(url_for("tickets"))


@app.route("/limpiar_resueltos")
def limpiar_resueltos():
    if "usuario" not in session:
        return redirect(url_for("login"))

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tickets WHERE estado='Resuelto'")
        conn.commit()

    flash("Tickets resueltos eliminados", "info")
    return redirect(url_for("tickets"))

def ver_usuarios():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT usuario, rol FROM usuarios")
        for u in cursor.fetchall():
            print(u)
           
# --------------------
# -----
# RUN
# -------------------------
if __name__ == "__main__":
    ver_usuarios() 
    app.run(debug=True)

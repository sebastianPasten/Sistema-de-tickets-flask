from flask import Flask, render_template

app = Flask(__name__)

tickets = [
    {"id": 1, "titulo": "Error al iniciar sesión", "estado": "Abierto"},
    {"id": 2, "titulo": "No carga la página", "estado": "En proceso"},
    {"id": 3, "titulo": "Problema con la base de datos", "estado": "Cerrado"},
]

@app.route("/")
def home():
    return render_template("tickets.html", tickets=tickets)

if __name__ == "__main__":
    app.run(debug=True)

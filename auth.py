from flask import Blueprint, render_template, request, redirect, url_for, session

auth_bp = Blueprint("auth", __name__)

# Simples para começo: usuário fixo em memória
USERS = {
    "admin": "senha123"
}

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = request.form.get("username")
        pw = request.form.get("password")
        if user in USERS and USERS[user] == pw:
            session["user"] = user
            return redirect(url_for("dashboard"))
        return render_template("login.html", error="Usuário ou senha inválidos.", active_page="login")
    return render_template("login.html", active_page="login")

@auth_bp.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("auth.login"))

def login_required(func):
    from functools import wraps

    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("auth.login"))
        return func(*args, **kwargs)
    return wrapper

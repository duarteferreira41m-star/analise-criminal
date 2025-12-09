from flask import Flask, request, jsonify, send_file, render_template
from importer import importar_planilha
from ai_agent import gerar_resposta, responder_pergunta_natural
from database import init_db
from analytics import get_year_series, get_month_stats
from pdf_report import gerar_relatorio_pdf
from auth import auth_bp, login_required
import os

app = Flask(__name__)
app.secret_key = "chave-super-secreta"  # troque em produção
app.register_blueprint(auth_bp, url_prefix="/auth")

init_db()

os.makedirs("uploads", exist_ok=True)
os.makedirs("relatorios", exist_ok=True)

@app.route("/")
def index():
    return render_template("index.html", active_page="home")

@app.route("/upload", methods=["POST"])
@login_required
def upload():
    file = request.files.get("file")
    if not file:
        return jsonify({"erro": "Nenhum arquivo enviado"}), 400

    path = os.path.join("uploads", file.filename)
    file.save(path)
    linhas = importar_planilha(path)

    return jsonify({"status": "ok", "importado": linhas})

@app.route("/analise", methods=["GET"])
@login_required
def analise():
    mes = request.args.get("mes", type=int)
    ano = request.args.get("ano", type=int)
    unidade = request.args.get("unidade")
    crime = request.args.get("crime")

    if not mes or not ano:
        return jsonify({"erro": "Informe mes=MM e ano=YYYY"}), 400

    resposta = gerar_resposta(mes, ano, unidade, crime)
    return jsonify({"resposta": resposta})

@app.route("/perguntar", methods=["POST"])
@login_required
def perguntar():
    data = request.json or {}
    pergunta = data.get("pergunta")
    mes = data.get("mes")
    ano = data.get("ano")
    unidade = data.get("unidade")
    crime = data.get("crime")

    if not mes or not ano:
        return jsonify({"erro": "Informe 'mes' (1–12) e 'ano' (YYYY)."}), 400

    try:
        mes = int(mes)
        ano = int(ano)
    except ValueError:
        return jsonify({"erro": "Parâmetros 'mes' e 'ano' devem ser numéricos."}), 400

    # Texto pronto do agente (seguindo suas regras)
    texto = responder_pergunta_natural(mes, ano, pergunta, unidade, crime)

    # Dados brutos de estatísticas para visualização (podem ser None)
    stats = get_month_stats(mes, ano, unidade, crime)

    return jsonify({
        "resposta": texto,
        "stats": stats
    })

@app.route("/api/serie_anual")
@login_required
def api_serie_anual():
    ano = request.args.get("ano", type=int)
    unidade = request.args.get("unidade")
    crime = request.args.get("crime")

    if not ano:
        return jsonify({"erro": "Informe ano=YYYY"}), 400

    serie = get_year_series(ano, unidade, crime)
    if not serie:
        return jsonify({"erro": "Sem dados para este ano."}), 404

    return jsonify(serie)

@app.route("/relatorio_pdf")
@login_required
def relatorio_pdf():
    mes = request.args.get("mes", type=int)
    ano = request.args.get("ano", type=int)
    unidade = request.args.get("unidade")
    crime = request.args.get("crime")

    if not mes or not ano:
        return "Informe mes=MM e ano=YYYY", 400

    filename = f"relatorio_{ano}_{mes:02d}.pdf"
    filepath = os.path.join("relatorios", filename)

    gerar_relatorio_pdf(mes, ano, filepath, unidade, crime)
    return send_file(filepath, as_attachment=True)

@app.route("/dashboard")
@login_required
def dashboard():
    # Página HTML que consome /api/serie_anual via JavaScript (Chart.js)
    return render_template("dashboard.html", active_page="dashboard")

@app.route("/upload_page", methods=["GET"])
@login_required
def upload_page():
    # Página com o formulário de upload (templates/upload_page.html)
    return render_template("upload_page.html", active_page="upload")


@app.route("/relatorios", methods=["GET"])
@login_required
def relatorios_page():
    # Página com o formulário para gerar PDF (templates/relatorios.html)
    return render_template("relatorios.html", active_page="relatorios")


@app.route("/agente", methods=["GET"])
@login_required
def agente_page():
    # Página estilo chat do agente de IA (templates/agente.html)
    return render_template("agente.html", active_page="ia")


if __name__ == "__main__":
    app.run(debug=True)

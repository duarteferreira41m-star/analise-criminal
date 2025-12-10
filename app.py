from flask import Flask, request, jsonify, send_file, render_template
from importer import importar_planilha
from ai_agent import gerar_resposta, responder_pergunta_natural, normalizar_mes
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

from importer import importar_planilha

@app.route("/upload", methods=["POST"])
@login_required
def upload():
    file = request.files.get("file")
    data_ref_str = request.form.get("data_ref")  # vindo de um <input type="date" name="data_ref">

    if not file:
        return jsonify({"erro": "Nenhum arquivo enviado"}), 400

    if not data_ref_str:
        return jsonify({"erro": "Informe a data de referência da planilha (data_ref)."}), 400

    path = os.path.join("uploads", file.filename)
    file.save(path)

    # Agora passando a data de referência para o novo importador
    linhas = importar_planilha(path, data_ref_str)

    return jsonify({"status": "ok", "importado": linhas})


@app.route("/analise", methods=["GET"])
@login_required
def analise():
    raw_mes = request.args.get("mes")
    mes = normalizar_mes(raw_mes)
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
    raw_mes = data.get("mes")
    ano = data.get("ano")
    unidade = data.get("unidade")
    crime = data.get("crime")

    # 1) Normalizar o mês (aceita número ou abreviação: jan, fev, mar...)
    mes = normalizar_mes(raw_mes)
    if mes is None:
        return jsonify({
            "erro": "Mês inválido. Use números (1–12) ou abreviações (jan, fev, mar, ...)."
        }), 400

    # 2) Validar ano
    try:
        ano = int(ano)
    except (TypeError, ValueError):
        return jsonify({"erro": "Ano inválido. Informe no formato YYYY."}), 400

    # 3) Chamar o agente de IA para gerar o texto de análise
    texto = responder_pergunta_natural(
        mes,         # mês já normalizado (1–12)
        ano,
        pergunta,
        unidade,
        crime
    )

    # 4) Obter as estatísticas brutas para os cards (chamada POSICIONAL)
    stats = get_month_stats(
        mes,      # 1º argumento: mês
        ano,      # 2º argumento: ano
        unidade,  # 3º: unidade (ou None)
        crime     # 4º: tipo de crime (ou None)
    )

    # 5) Retornar JSON com texto + stats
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

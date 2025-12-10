from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from datetime import datetime
from analytics import get_month_stats

def gerar_relatorio_pdf(mes, ano, filepath, unidade=None, crime=None):
    stats = get_month_stats(mes, ano, unidade, crime)
    c = canvas.Canvas(filepath, pagesize=A4)
    largura, altura = A4

    titulo = f"Relatório Criminal - {mes:02d}/{ano}"
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, altura - 50, titulo)

    c.setFont("Helvetica", 10)
    c.drawString(50, altura - 70, f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}")

    if not stats:
        c.drawString(50, altura - 100, "Não há dados para o período selecionado.")
        c.save()
        return

    y = altura - 110
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Resumo geral:")
    y -= 20

    c.setFont("Helvetica", 10)
    c.drawString(50, y, f"Total de ocorrências: {stats['total']}")
    y -= 15
    c.drawString(50, y, f"Crime mais frequente: {stats['top_crime']}")
    y -= 25

    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Por unidade:")
    y -= 20
    c.setFont("Helvetica", 10)
    for u, val in stats["por_unidade"].items():
        c.drawString(60, y, f"- {u}: {val}")
        y -= 15

    y -= 10
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Por tipo de crime:")
    y -= 20
    c.setFont("Helvetica", 10)
    for cr, val in stats["por_crime"].items():
        c.drawString(60, y, f"- {cr}: {val}")
        y -= 15
        if y < 100:
            c.showPage()
            y = altura - 50

    y -= 10
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Comparações e projeção:")
    y -= 20
    c.setFont("Helvetica", 10)

    aa = stats["ano_anterior"]
    if aa:
        c.drawString(50, y, f"Comparação com {mes:02d}/{aa['year']}: "
                             f"{aa['variacao_absoluta']} ocorrências "
                             f"({aa['variacao_percentual']}%).")
        y -= 15

    ma = stats["mes_anterior"]
    if ma:
        c.drawString(50, y, f"Comparação com {ma['month']:02d}/{ano}: "
                             f"{ma['variacao_absoluta']} ocorrências "
                             f"({ma['variacao_percentual']}%).")
        y -= 15

    proj = stats["projecao_ano"]
    if proj:
        c.drawString(50, y, f"Projeção anual {ano}: {proj['projecao_total_ano']} ocorrências "
                             f"(média {proj['media_mensal']} em {proj['meses_considerados']} meses).")

    c.save()

from analytics import get_month_stats, get_year_series

SYSTEM_PROMPT = """
Você é um analista criminal virtual do sistema Analise Criminal AI, especializado em interpretar dados de criminalidade.
Responda SEMPRE em português do Brasil, de forma objetiva, profissional e em até 8 linhas.
Regras:
1) Informe claramente o período analisado (mês/ano) e filtros (unidade, tipo de crime).
2) Traga total de crimes, top 1 crime, e destaque a unidade mais crítica.
3) Compare com o mesmo mês do ano anterior e com o mês anterior do mesmo ano, se houver dados.
4) Apresente projeção anual com base na média mensal acumulada.
5) Indique variação absoluta e percentual quando possível.
6) Não invente números. Se não houver dados, diga isso claramente.
7) Sugira próxima ação (ex.: filtrar outra unidade, outro mês, enviar nova planilha).
"""
# Mapas de abreviações e nomes de meses para número
MESES_MAP = {
    "JAN": 1, "FEV": 2, "MAR": 3, "ABR": 4, "MAI": 5, "JUN": 6,
    "JUL": 7, "AGO": 8, "SET": 9, "OUT": 10, "NOV": 11, "DEZ": 12
}

def normalizar_mes(valor):
    """
    Aceita:
      - número (1,2,...)
      - string (“1”, “01”)
      - abreviações (“jan”, “Fev”, “SET”)
    Retorna número do mês ou None.
    """
    if valor is None:
        return None

    # Se já é número
    try:
        n = int(valor)
        if 1 <= n <= 12:
            return n
    except:
        pass

    # Se for string e abreviação
    s = str(valor).strip().upper()
    if s in MESES_MAP:
        return MESES_MAP[s]

    return None

def _nome_mes(m):
    meses = {
        1: "janeiro", 2: "fevereiro", 3: "março", 4: "abril",
        5: "maio", 6: "junho", 7: "julho", 8: "agosto",
        9: "setembro", 10: "outubro", 11: "novembro", 12: "dezembro"
    }
    return meses.get(m, str(m))

def gerar_resposta(mes, ano, unidade=None, crime=None):
    stats = get_month_stats(mes, ano, unidade, crime)

    if not stats:
        return ("Não há dados registrados para "
                f"{_nome_mes(mes)} de {ano}. "
                "Envie a planilha desse período para habilitar a análise. 📄")

    label_unidade = f" | Unidade: {unidade}" if unidade else " | Unidades: todas"
    label_crime = f" | Crime: {crime}" if crime else " | Crimes: todos"

    total = stats["total"]
    top_crime = stats["top_crime"]
    unidade_critica = max(stats["por_unidade"], key=stats["por_unidade"].get)

    txt = f"📊 Análise de {_nome_mes(mes)} / {ano}{label_unidade}{label_crime}\n"
    txt += f"- Total de ocorrências: **{total}**, crime mais frequente: **{top_crime}**.\n"
    txt += f"- Unidade com maior número de registros: **{unidade_critica}** ({stats['por_unidade'][unidade_critica]} ocorrências).\n"

    # Comparação com mesmo mês do ano anterior
    aa = stats["ano_anterior"]
    if aa:
        var_abs = aa["variacao_absoluta"]
        var_pct = f"{aa['variacao_percentual']}%" if aa["variacao_percentual"] is not None else "N/A"
        direcao = "acréscimo" if var_abs > 0 else "redução" if var_abs < 0 else "estabilidade"
        txt += (f"- vs. {_nome_mes(mes)} / {aa['year']}: {direcao} de **{abs(var_abs)}** ocorrências "
                f"({var_pct}).\n")
    else:
        txt += f"- Não há dados para {_nome_mes(mes)} / {ano-1} para comparação anual.\n"

    # Comparação com mês anterior no mesmo ano
    ma = stats["mes_anterior"]
    if ma:
        var_abs2 = ma["variacao_absoluta"]
        var_pct2 = f"{ma['variacao_percentual']}%" if ma["variacao_percentual"] is not None else "N/A"
        direcao2 = "acima" if var_abs2 > 0 else "abaixo" if var_abs2 < 0 else "igual"
        txt += (f"- Em relação a {_nome_mes(ma['month'])} / {ano}: mês atual está **{direcao2}** em "
                f"{abs(var_abs2)} ocorrências ({var_pct2}).\n")
    else:
        txt += "- Sem dados do mês anterior neste ano para comparação mensal.\n"

    # Projeção anual
    proj = stats["projecao_ano"]
    if proj:
        txt += (f"- Projeção {ano}: com base em {proj['meses_considerados']} meses "
                f"(acumulado {proj['acumulado_ano']} / média {proj['media_mensal']}), "
                f"projeta-se cerca de **{proj['projecao_total_ano']}** ocorrências no ano.\n")

    txt += "🔎 Sugestão: analise outra unidade ou mês para entender melhor o padrão de criminalidade."

    return txt

# (Opcional) Função para responder perguntas em linguagem natural
def responder_pergunta_natural(mes, ano, pergunta, unidade=None, crime=None):
    """
    Aqui você pode futuramente integrar um LLM externo para interpretar 'pergunta'
    e ajustar filtros (unidade, crime, mês).
    Por enquanto, reaproveitamos gerar_resposta com os filtros informados.
    """
    return gerar_resposta(mes, ano, unidade, crime)

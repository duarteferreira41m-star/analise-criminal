from database import get_connection
import pandas as pd

def _get_dataframe(query, params):
    conn = get_connection()
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

def get_month_stats(month, year, unidade=None, crime_type=None):
    mes_str = f"{int(month):02d}"
    ano_str = str(year)

    # Dados do mês/ano atual
    query = """
        SELECT date, unidade, crime_type, count
        FROM crime_records
        WHERE strftime('%m', date)=? AND strftime('%Y', date)=?
    """
    params = [mes_str, ano_str]

    if unidade:
        query += " AND unidade=?"
        params.append(unidade)

    if crime_type:
        query += " AND crime_type=?"
        params.append(crime_type)

    df = _get_dataframe(query, params)

    if df.empty:
        return None

    resumo = {
        "month": int(month),
        "year": int(year),
        "total": int(df["count"].sum()),
        "por_unidade": df.groupby("unidade")["count"].sum().astype(int).to_dict(),
        "por_crime": df.groupby("crime_type")["count"].sum().astype(int).to_dict(),
        "top_crime": df.groupby("crime_type")["count"].sum().idxmax()
    }

    # Comparação com mesmo mês do ano anterior
    prev_year = year - 1
    df_prev = _get_dataframe("""
        SELECT count FROM crime_records
        WHERE strftime('%m', date)=? AND strftime('%Y', date)=?
    """, [mes_str, str(prev_year)])

    if not df_prev.empty:
        prev_total = int(df_prev["count"].sum())
        diff = resumo["total"] - prev_total
        pct = round(diff / prev_total * 100, 2) if prev_total > 0 else None
        resumo["ano_anterior"] = {
            "year": prev_year,
            "total": prev_total,
            "variacao_absoluta": diff,
            "variacao_percentual": pct
        }
    else:
        resumo["ano_anterior"] = None

    # Comparação com mês anterior no mesmo ano
    if month > 1:
        mes_ant = month - 1
        df_mes_ant = _get_dataframe("""
            SELECT count FROM crime_records
            WHERE strftime('%m', date)=? AND strftime('%Y', date)=?
        """, [f"{mes_ant:02d}", ano_str])

        if not df_mes_ant.empty:
            ant_total = int(df_mes_ant["count"].sum())
            diff2 = resumo["total"] - ant_total
            pct2 = round(diff2 / ant_total * 100, 2) if ant_total > 0 else None
            resumo["mes_anterior"] = {
                "month": mes_ant,
                "total": ant_total,
                "variacao_absoluta": diff2,
                "variacao_percentual": pct2
            }
        else:
            resumo["mes_anterior"] = None
    else:
        resumo["mes_anterior"] = None

    # Projeção para o ano vigente (base média mensal até o mês atual)
    df_ano = _get_dataframe("""
        SELECT strftime('%m', date) AS mes, SUM(count) AS total
        FROM crime_records
        WHERE strftime('%Y', date)=?
        GROUP BY mes
    """, [ano_str])

    if not df_ano.empty:
        df_ano["mes_int"] = df_ano["mes"].astype(int)
        df_ano = df_ano[df_ano["mes_int"] <= int(month)]
        meses_com_dado = len(df_ano)
        soma = int(df_ano["total"].sum())
        media_mensal = soma / meses_com_dado if meses_com_dado > 0 else 0
        proj = int(round(media_mensal * 12))

        resumo["projecao_ano"] = {
            "meses_considerados": meses_com_dado,
            "acumulado_ano": soma,
            "media_mensal": round(media_mensal, 2),
            "projecao_total_ano": proj
        }
    else:
        resumo["projecao_ano"] = None

    return resumo

def get_year_series(year, unidade=None, crime_type=None):
    ano_str = str(year)
    query = """
        SELECT strftime('%m', date) AS mes, unidade, crime_type, SUM(count) AS total
        FROM crime_records
        WHERE strftime('%Y', date)=?
    """
    params = [ano_str]

    if unidade:
        query += " AND unidade=?"
        params.append(unidade)
    if crime_type:
        query += " AND crime_type=?"
        params.append(crime_type)

    query += " GROUP BY mes, unidade, crime_type"

    df = _get_dataframe(query, params)

    if df.empty:
        return None

    # Série mensal total do batalhão
    serie_mes = df.groupby("mes")["total"].sum().reindex(
        [f"{i:02d}" for i in range(1, 13)],
        fill_value=0
    ).astype(int).to_dict()

    # Ranking de unidades no ano
    ranking_unidades = df.groupby("unidade")["total"].sum().sort_values(
        ascending=False
    ).astype(int).to_dict()

    # Mapa de calor: unidade x crime_type
    heatmap = (
        df.pivot_table(index="unidade", columns="crime_type", values="total", aggfunc="sum")
        .fillna(0)
        .astype(int)
        .to_dict()
    )

    return {
        "year": year,
        "serie_mensal_total": serie_mes,
        "ranking_unidades": ranking_unidades,
        "heatmap_unidade_crime": heatmap
    }

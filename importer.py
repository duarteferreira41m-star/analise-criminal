import pandas as pd
from datetime import datetime
from database import get_connection

# Unidades válidas no sistema (forma "normalizada")
UNIDADES_VALIDAS = [
    "1ª CIA", "2ª CIA", "3ª CIA", "4ª CIA", "5ª CIA", "6ª CIA", "BATALHÃO", "FT"
]

# Crimes válidos (forma normalizada / usada no banco)
CRIMES_VALIDOS = [
    "Roubo outros",
    "Roubo de veículo",
    "Furto outros",
    "Furto de veículo",
    "Latrocínio",
    "Homicídio",
    "Roubo a carga",
    "Roubo a banco",
    "Suicídio",
]

# Mapeia o texto do cabeçalho da planilha para o nome de crime usado no sistema
CRIME_MAP = {
    "FURTO OUTROS": "Furto outros",
    "HOMICÍDIO": "Homicídio",
    "ROUBO OUTROS": "Roubo outros",
    "ROUBO DE VEÍCULO": "Roubo de veículo",
    "FURTO VEÍCULOS": "Furto de veículo",
    "LATROCÍNIO": "Latrocínio",
    "ROUBO A BANCO": "Roubo a banco",
    # "ESTUPRO": "Estupro",  # não incluído em CRIMES_VALIDOS por enquanto
    # "TOTAL GERAL": ...     # resumo, não inserimos linha a linha
}

# Mapeia o texto de unidade da planilha para a unidade normalizada do sistema
UNIDADE_MAP = {
    "1ª Cia PM": "1ª CIA",
    "2ª Cia PM": "2ª CIA",
    "3ª Cia PM": "3ª CIA",
    "4ª Cia PM": "4ª CIA",
    "5ª Cia PM": "5ª CIA",
    "6ª Cia PM": "6ª CIA",
    "10º BPM/M": "BATALHÃO",
}

# Meses em português -> número
MESES_MAP = {
    "JANEIRO": 1,
    "FEVEREIRO": 2,
    "MARÇO": 3,
    "MARCO": 3,
    "ABRIL": 4,
    "MAIO": 5,
    "JUNHO": 6,
    "JULHO": 7,
    "AGOSTO": 8,
    "SETEMBRO": 9,
    "OUTUBRO": 10,
    "NOVEMBRO": 11,
    "DEZEMBRO": 12,
}


def _normalizar_crime_label(label: str):
    """
    Converte o texto do cabeçalho da planilha (maiúsculo) para o crime interno.
    Retorna None se o crime não for suportado.
    """
    if label is None:
        return None
    upper = str(label).strip().upper()
    return CRIME_MAP.get(upper)


def _normalizar_unidade(label: str):
    """
    Converte '1ª Cia PM' -> '1ª CIA', etc.
    Se não estiver no mapa, devolve o próprio texto aparado.
    """
    if label is None:
        return None
    label_str = str(label).strip()
    return UNIDADE_MAP.get(label_str, label_str)


def _obter_mes_num(valor):
    """
    Recebe 'Janeiro', 'FEVEREIRO', etc. e devolve o número do mês.
    Retorna None se não conseguir converter.
    """
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    s = str(valor).strip().upper()
    return MESES_MAP.get(s)


def _obter_prev_total(cursor, crime_type: str, unidade: str, ano: int, mes: int):
    """
    Soma tudo o que já existe no banco para (crime_type, unidade) naquele ano/mês.
    Usamos date no formato 'YYYY-MM-DD'.
    """
    year_month = f"{ano:04d}-{mes:02d}"
    cursor.execute(
        """
        SELECT COALESCE(SUM(count), 0)
        FROM crime_records
        WHERE crime_type = ?
          AND unidade = ?
          AND substr(date, 1, 7) = ?
        """,
        (crime_type, unidade, year_month),
    )
    row = cursor.fetchone()
    return int(row[0]) if row and row[0] is not None else 0


def importar_planilha(path: str, data_ref_str: str) -> int:
    """
    Importa uma planilha no formato oficial (tabelas por crime, linhas de meses,
    colunas de unidades 1ª Cia PM, 2ª Cia PM, ..., 10º BPM/M, com colunas de ano 2024/2025).

    A data_ref_str (YYYY-MM-DD) é a data até a qual os dados estão acumulados.
    A lógica é:
      - Lê o valor "acumulado no mês" na planilha para (crime, unidade, mês, ano_ref)
      - Busca no banco o total já registrado para esse conjunto (crime, unidade, ano_ref, mês)
      - Insere no banco apenas a DIFERENÇA (delta > 0), usando data_ref como campo "date".

    Exemplo: se no mês de Outubro/2025 a 1ª CIA tinha 50 roubos ontem e hoje a planilha
    traz 55, o sistema grava apenas 5 para a data de hoje.

    Retorna o número de registros inseridos.
    """
    # Converte data de referência
    try:
        data_ref = datetime.strptime(data_ref_str, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("data_ref_str deve estar no formato YYYY-MM-DD")

    ano_ref = data_ref.year

    # Lê primeira aba (ou poderia iterar por todas se necessário)
    xls = pd.ExcelFile(path)
    sheet_name = xls.sheet_names[0]
    df = pd.read_excel(xls, sheet_name=sheet_name, header=None)

    conn = get_connection()
    cursor = conn.cursor()

    inseridos = 0
    num_rows = df.shape[0]

    row = 0
    while row < num_rows:
        crime_label = df.iloc[row, 0]
        crime_type = _normalizar_crime_label(crime_label)

        if crime_type is None:
            # Não é cabeçalho de crime suportado, segue para próxima linha
            row += 1
            continue

        # Estrutura esperada:
        # row:     nome do crime (ex.: "FURTO OUTROS")
        # row + 1: cabeçalho de unidades ("Mês", "1ª Cia PM", ..., "10º BPM/M")
        # row + 2: linha de anos por coluna (NaN, 2024, 2025, 2024, 2025, ...)
        header_row_1 = row + 1
        header_row_2 = row + 2

        if header_row_2 >= num_rows:
            break

        h1 = df.iloc[header_row_1].tolist()
        h2 = df.iloc[header_row_2].tolist()

        # Descobre quais colunas pertencem ao ano de referência (ano_ref)
        # e quais unidades essas colunas representam.
        colunas_alvo = []  # lista de (col_idx, unidade_normalizada)

        for col_idx, (unidade_raw, ano_val) in enumerate(zip(h1, h2)):
            if col_idx == 0:
                # coluna 0 é "Mês"
                continue
            if pd.isna(ano_val):
                continue
            try:
                ano_col = int(ano_val)
            except (TypeError, ValueError):
                continue

            if ano_col != ano_ref:
                continue

            # Determina o rótulo da unidade. Na planilha, o texto da unidade está
            # normalmente na coluna anterior (par 2024/2025).
            if pd.isna(unidade_raw):
                busca = col_idx - 1
                while busca >= 0 and pd.isna(h1[busca]):
                    busca -= 1
                unidade_header = h1[busca] if busca >= 0 else None
            else:
                unidade_header = unidade_raw

            unidade_norm = _normalizar_unidade(unidade_header)
            if not unidade_norm:
                continue

            colunas_alvo.append((col_idx, unidade_norm))

        # Agora percorremos as linhas de meses (row+3 em diante)
        data_row = row + 3
        while data_row < num_rows:
            mes_val = df.iloc[data_row, 0]
            if pd.isna(mes_val):
                break

            mes_num = _obter_mes_num(mes_val)
            if mes_num is None:
                # Pode ser "Total" ou algo fora da lista de meses -> encerra bloco
                break

            # Para cada coluna/unidade daquele ano, lê o valor e calcula delta
            for col_idx, unidade_norm in colunas_alvo:
                valor = df.iloc[data_row, col_idx]

                if pd.isna(valor):
                    continue

                try:
                    cumulativo = int(valor)
                except (TypeError, ValueError):
                    continue

                # Soma que já existe no banco para esse conjunto (ano_ref, mes_num, crime_type, unidade)
                prev_total = _obter_prev_total(cursor, crime_type, unidade_norm, ano_ref, mes_num)

                delta = cumulativo - prev_total
                if delta <= 0:
                    # Nada novo para registrar (ou correção para baixo, que estamos ignorando)
                    continue

                cursor.execute(
                    """
                    INSERT INTO crime_records (date, unidade, crime_type, count)
                    VALUES (?, ?, ?, ?)
                    """,
                    (data_ref.isoformat(), unidade_norm, crime_type, int(delta)),
                )
                inseridos += 1

            data_row += 1

        # Pula para depois do bloco desse crime
        row = data_row + 1

    conn.commit()
    conn.close()

    return inseridos

import pandas as pd
from database import get_connection

UNIDADES_VALIDAS = [
    "1ª CIA", "2ª CIA", "3ª CIA", "4ª CIA", "5ª CIA", "6ª CIA", "FT"
]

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

def importar_planilha(filepath):
    df = pd.read_excel(filepath)

    # Normalização básica
    df["Unidade"] = df["Unidade"].str.upper().str.replace("CIA FT", "FT").str.strip()

    df_melt = df.melt(
        id_vars=["Data", "Unidade"],
        value_vars=CRIMES_VALIDOS,
        var_name="Crime",
        value_name="Count"
    )

    df_melt["Data"] = pd.to_datetime(df_melt["Data"]).dt.date

    conn = get_connection()
    cursor = conn.cursor()

    inseridos = 0
    for _, row in df_melt.iterrows():
        if pd.isna(row["Count"]) or int(row["Count"]) == 0:
            continue

        cursor.execute("""
            INSERT INTO crime_records (date, unidade, crime_type, count)
            VALUES (?, ?, ?, ?)
        """, (str(row["Data"]), row["Unidade"], row["Crime"], int(row["Count"])))
        inseridos += 1

    conn.commit()
    conn.close()

    return inseridos

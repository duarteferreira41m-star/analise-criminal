# Crime Insights AI – 10º Batalhão de Caçadores

Sistema de **análise criminal** com foco no 10º Batalhão, integrado a um **agente de IA** para estatísticas, comparação histórica e projeções de criminalidade.

## ✨ Funcionalidades

- Upload de planilhas Excel com dados criminais por unidade.
- Banco de dados SQLite com tabela `crime_records`.
- Estatísticas por mês/ano, unidade e tipo de crime.
- Comparação:
  - Mês atual × mesmo mês do ano anterior (ex.: jan/2025 vs jan/2024).
  - Mês atual × mês anterior no mesmo ano.
- Projeção anual com base na média mensal acumulada.
- Relatório em PDF com resumo, comparações e projeção.
- Dashboard web com:
  - Cards de resumo (total, unidade crítica, mês crítico).
  - Gráfico de série mensal.
  - Ranking de unidades.
  - Mapa de calor (unidade x tipo de crime).
- Autenticação simples (login) e painel protegido.

---

## 🧱 Estrutura do projeto

```text
.
├── app.py
├── database.py
├── importer.py
├── analytics.py
├── ai_agent.py
├── pdf_report.py
├── auth.py
├── crime_db.sqlite3         # criado automaticamente
├── uploads/                 # planilhas enviadas
├── relatorios/              # PDFs gerados
└── templates/
    ├── login.html
    ├── index.html (opcional)
    └── dashboard.html

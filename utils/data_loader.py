import os
import time
from pathlib import Path

import pandas as pd
import streamlit as st

# Diretório raiz do projeto (bd_ce/), para que os CSVs sejam encontrados
# independentemente de qual pasta a aplicação foi iniciada.
BASE_DIR = Path(__file__).resolve().parent.parent

# Colunas padronizadas de todo arquivo/aba de CE (sempre exatamente 4, nesta ordem)
COLUNAS_CE = ["Data", "Equipamento", "Numero_CE", "Inoperancia_Minutos"]

# Nome exato da aba lida nas planilhas online
ABA_PLANILHA = "BD_Looker"


def _id_planilha(chave, padrao, chave_legada=None):
    """Obtém o ID da Planilha Google via Streamlit Secrets ou variável de ambiente,
    mantendo o valor padrão como fallback seguro para garantir funcionamento imediato."""
    for k in filter(None, (chave, chave_legada)):
        try:
            valor = st.secrets.get(k)
        except Exception:
            valor = None
        valor = valor or os.getenv(k)
        if valor:
            return valor
    return padrao


# Fonte de dados de cada ano.
# - Anos com "planilha" são lidos online (Google Planilhas) com fallback para o CSV local,
#   se o arquivo existir (a reserva de um ano em andamento é opcional; ela é exportada no fechamento).
# - Anos sem "planilha" são sempre lidos do CSV local (dados fechados / históricos).
# Para incluir um novo ano: crie a planilha com a aba BD_Looker, compartilhe como
# "Qualquer pessoa com o link → Leitor" e adicione a entrada abaixo.
FONTES_POR_ANO = {
    2024: {"csv": "Controle_de_CE_2024_-_BD_Looker.csv"},
    2025: {"csv": "Controle_de_CE_2025_-_BD_Looker.csv"},
    2026: {"csv": "Controle_de_CE_2026_-_BD_Looker.csv",
           "planilha": _id_planilha("SPREADSHEET_ID_2026", "1b5Mv47_1BnW7yy7U2ijL46qo4vmEDIWNcI0DZiMOWZ0",
                                    chave_legada="SPREADSHEET_ID")},
    2027: {"csv": "Controle_de_CE_2027_-_BD_Looker.csv",
           "planilha": _id_planilha("SPREADSHEET_ID_2027", "1dO4rVnPuZk_Ymujzt9xSdztdUwHzwu5poT-Ou5jivAQ")},
}

# Dicionário de meses para exibição amigável
MESES = {
    1: "jan", 2: "fev", 3: "mar", 4: "abr", 5: "mai", 6: "jun",
    7: "jul", 8: "ago", 9: "set", 10: "out", 11: "nov", 12: "dez"
}


def _limpar_id(serie):
    """Normaliza IDs de equipamento/série: remove parte decimal e zeros à
    esquerda, evitando que um ID que seja só zeros vire string vazia."""
    s = serie.astype(str).str.split('.').str[0].str.lstrip("0")
    return s.replace("", "0")


def _ler_csv_local(nome_arquivo):
    """Lê o CSV local de um ano; se o arquivo não existir, retorna um DataFrame vazio."""
    caminho = BASE_DIR / nome_arquivo
    if not caminho.exists():
        return pd.DataFrame(columns=COLUNAS_CE)
    df = pd.read_csv(caminho, encoding="utf-8")
    df.columns = COLUNAS_CE
    return df


def _ler_planilha(spreadsheet_id):
    """Lê a aba BD_Looker de uma Planilha Google pelo export CSV público (gviz)."""
    # O timestamp evita que o Google devolva uma versão em cache
    url = (f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/gviz/tq"
           f"?tqx=out:csv&sheet={ABA_PLANILHA}&_t={int(time.time())}")
    try:
        df = pd.read_csv(url, encoding="utf-8")
    except pd.errors.EmptyDataError:
        # Planilha totalmente em branco: lida com sucesso, apenas sem registros
        return pd.DataFrame(columns=COLUNAS_CE)
    # Validação crítica: uma planilha privada devolve a página HTML de login, e uma aba
    # com nome errado faz o Google devolver silenciosamente a PRIMEIRA aba da planilha.
    # Em ambos os casos o Pandas lê sem erro, mas com formato incorreto (dezenas de colunas).
    # Um arquivo correto de CE deve ter exatamente 4 colunas de dados.
    if len(df.columns) != len(COLUNAS_CE):
        raise ValueError("Formato de colunas incorreto. Planilha possivelmente privada ou aba inexistente.")
    df.columns = COLUNAS_CE
    return df


def _carregar_ano(ano, fonte):
    """Carrega os registros de um ano conforme sua fonte (online com fallback, ou CSV local).
    Retorna (DataFrame, True se os dados vieram da planilha online)."""
    online = False
    if fonte.get("planilha"):
        try:
            df = _ler_planilha(fonte["planilha"])
            online = True
            if df.empty:
                st.sidebar.info(f"📭 Planilha de {ano} lida online — ainda sem registros.")
        except Exception:
            reserva = ("Carregando arquivo local." if (BASE_DIR / fonte["csv"]).exists()
                       else "Não há arquivo local de reserva para este ano.")
            st.sidebar.warning(f"⚠️ Não foi possível carregar {ano} online (verifique se a planilha está compartilhada para 'Qualquer pessoa com o link' ler). {reserva}")
            df = _ler_csv_local(fonte["csv"])
    else:
        df = _ler_csv_local(fonte["csv"])
    df["Ano"] = ano
    return df, online


# Carregamento de Dados com Caching e suporte híbrido (anos ativos podem ser online)
# ttl=600 garante que as planilhas online se auto-atualizem a cada 10 minutos
@st.cache_data(ttl=600)
def carregar_dados_sistema():
    frames = {}
    for ano, fonte in FONTES_POR_ANO.items():
        df_ano, online = _carregar_ano(ano, fonte)
        if df_ano.empty:
            continue
        # Proteção contra planilha de ano novo criada como cópia da anterior: se os
        # registros forem idênticos aos de outro ano, ignora para não duplicar os totais.
        copia_de = next((a for a, d in frames.items()
                         if d[COLUNAS_CE].reset_index(drop=True).equals(df_ano[COLUNAS_CE].reset_index(drop=True))), None)
        if copia_de is not None:
            st.sidebar.warning(f"⚠️ A planilha de {ano} contém exatamente os mesmos registros de {copia_de} (provável cópia) e foi ignorada para não duplicar os totais. Limpe a aba {ABA_PLANILHA} de {ano}, mantendo só o cabeçalho.")
            continue
        if online:
            st.sidebar.success(f"⚡ Dados de {ano} carregados online da Planilha Google!")
        frames[ano] = df_ano

    df = pd.concat(frames.values(), ignore_index=True)

    # Carregamento de locais sempre local (dados estáticos de cadastro)
    locais = pd.read_csv(BASE_DIR / "Controle_de_CE_-_locais.csv", encoding="utf-8")
    locais.columns = ["Serie", "Locais", "Sentido"]

    # Tratamento da data
    df["Data"] = pd.to_datetime(df["Data"], dayfirst=True, errors="coerce")

    # Avisa quando há datas que não puderam ser interpretadas (ficam de fora do histórico mensal)
    qtd_datas_invalidas = int(df["Data"].isna().sum())
    if qtd_datas_invalidas:
        st.sidebar.info(f"ℹ️ {qtd_datas_invalidas} registro(s) com data inválida foram ignorados no histórico mensal.")

    df["Mes"] = df["Data"].dt.month
    # Conversão numérica defensiva (dados online podem vir como texto)
    df["Inoperancia_Minutos"] = pd.to_numeric(df["Inoperancia_Minutos"], errors="coerce")
    df["Inoperancia_Horas"] = df["Inoperancia_Minutos"] / 60

    # Limpeza preventiva dos IDs de equipamento (remove decimais indesejados e zeros à esquerda)
    df["Equipamento"] = _limpar_id(df["Equipamento"])
    locais["Serie"] = _limpar_id(locais["Serie"])

    # Uma série repetida no cadastro duplicaria os registros no merge (horas contadas em dobro).
    # Mantém o primeiro cadastro e avisa para que o arquivo de locais seja corrigido.
    series_repetidas = sorted(locais.loc[locais["Serie"].duplicated(), "Serie"].unique())
    if series_repetidas:
        st.sidebar.warning(f"⚠️ Série(s) cadastrada(s) mais de uma vez em Controle_de_CE_-_locais.csv: {', '.join(series_repetidas)}. Usando o primeiro cadastro — corrija o arquivo.")
        locais = locais.drop_duplicates(subset="Serie", keep="first")

    # Tratamento de quebras de linha nas colunas do cadastro de locais (melhora visual de tabelas/selectboxes)
    locais["Locais"] = locais["Locais"].astype(str).str.replace(r'\r?\n', ' / ', regex=True).str.strip()
    locais["Sentido"] = locais["Sentido"].astype(str).str.replace(r'\r?\n', ' / ', regex=True).str.strip()

    # Mesclar dados de CE com as informações cadastrais de locais
    # (descarta a coluna "Serie" duplicada após o merge)
    df = df.merge(locais, left_on="Equipamento", right_on="Serie", how="left").drop(columns="Serie")

    # Preencher valores nulos caso algum equipamento não esteja cadastrado na planilha Controle_de_CE_-_locais.csv
    df["Locais"] = df["Locais"].fillna("Não Cadastrado")
    df["Sentido"] = df["Sentido"].fillna("Não Cadastrado")

    return df

import streamlit as st
import plotly.express as px

# Cor de acento (verde CET) reutilizada nas barras dos gráficos
COR_ACENTO = "#c8f050"

# Paleta de verde moderno em degradê para os anos (estender ao incluir um novo ano)
CORES_POR_ANO = {"2024": "#c8f050", "2025": "#84cc16", "2026": "#10b981", "2027": "#14b8a6"}


def _explodir_ces(df_sub):
    """Expande registros com CEs combinadas por '|' em uma linha por CE,
    descartando valores vazios. Preserva as demais colunas (ex.: Ano, Horas)."""
    out = df_sub.copy()
    out["Numero_CE"] = out["Numero_CE"].astype(str).str.split(r'\s*\|\s*')
    out = out.explode("Numero_CE")
    out["Numero_CE"] = out["Numero_CE"].str.strip()
    return out[out["Numero_CE"] != ""]


def _contar_ces_unicas(serie):
    """Conta CEs distintas em uma série, tratando valores combinados por '|'."""
    s = serie.dropna().astype(str).str.split(r'\s*\|\s*').explode().str.strip()
    return s[s != ""].nunique()


def _aplicar_tema(fig):
    """Aplica o tema visual comum (fundo transparente, cor da fonte) aos gráficos."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#cbd5e1",
        autosize=True,
    )
    return fig


def render_metrics(dff):
    """
    Calcula e renderiza os cartões de métricas premium na tela.
    """
    # Contagem de CEs tratando valores combinados por pipe (ex.: "CE: 09 | CE: 10")
    # e considerando o Ano para que CEs com mesmo número em anos diferentes sejam
    # computadas individualmente.
    exploded = _explodir_ces(dff[["Numero_CE", "Ano"]].dropna())
    total_ce = exploded[["Numero_CE", "Ano"]].drop_duplicates().shape[0]

    total_horas = dff["Inoperancia_Horas"].sum()
    total_equip = dff["Equipamento"].nunique()
    media_horas = dff["Inoperancia_Horas"].mean() if len(dff) > 0 else 0

    # Formatação de números no padrão brasileiro
    total_horas_fmt = f"{total_horas:,.0f}".replace(",", ".")
    media_horas_fmt = f"{media_horas:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-label'>Número CE's</div>
            <div class='metric-value'>{total_ce}</div>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-label'>Inoperância Acumulada</div>
            <div class='metric-value'>{total_horas_fmt}h</div>
        </div>
        """, unsafe_allow_html=True)
    with c3:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-label'>Equipamentos Afetados</div>
            <div class='metric-value'>{total_equip}</div>
        </div>
        """, unsafe_allow_html=True)
    with c4:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-label'>Média Horas / Ocorrência</div>
            <div class='metric-value'>{media_horas_fmt}h</div>
        </div>
        """, unsafe_allow_html=True)


def render_impact_charts(dff):
    """
    Gera e renderiza a seção contendo os gráficos do Top 10 CEs e Ranking de Equipamentos.
    """
    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("#### ⏳ CEs com maior impacto (Top 10)")
        # Explode CEs combinadas para que cada CE apareça individualmente no ranking,
        # de forma consistente com o card de métrica e a tabela analítica.
        dff_ce = _explodir_ces(dff[["Numero_CE", "Ano", "Inoperancia_Horas"]].dropna(subset=["Numero_CE"]))
        ce_group = (dff_ce.groupby(["Numero_CE", "Ano"])["Inoperancia_Horas"]
                    .sum().sort_values(ascending=True).tail(10).reset_index())
        ce_group["CE_ID"] = ce_group["Numero_CE"].astype(str) + " (" + ce_group["Ano"].astype(str) + ")"
        fig_ce = px.bar(ce_group, x="Inoperancia_Horas", y="CE_ID",
                        orientation="h", text="Inoperancia_Horas",
                        color_discrete_sequence=[COR_ACENTO],
                        custom_data=["Numero_CE", "Ano"],
                        labels={"Inoperancia_Horas": "Inoperância em Horas", "CE_ID": "Número de CE's"})

        # Customização visual do gráfico (bordas arredondadas, fundo transparente, tooltip premium)
        fig_ce.update_traces(
            texttemplate="%{text:.1f}h",
            textposition="outside",
            hovertemplate="<b>%{customdata[0]}</b><br><b>Ano:</b> %{customdata[1]}<br><b>Inoperância:</b> %{x:.1f} horas<extra></extra>",
            marker=dict(cornerradius=6)
        )
        _aplicar_tema(fig_ce)
        fig_ce.update_layout(
            margin=dict(l=10, r=40, t=10, b=10),
            xaxis=dict(showgrid=False, showticklabels=False),
            yaxis=dict(
                showgrid=False,
                tickmode="array",
                tickvals=ce_group["CE_ID"],
                ticktext=ce_group["Numero_CE"]
            ),
            height=360
        )
        st.plotly_chart(fig_ce, width="stretch", config={'displayModeBar': False, 'responsive': True})

    with col_b:
        st.markdown("#### 🚦 Ranking de Equipamentos mais Inoperantes")
        eq_group = (dff.groupby("Equipamento")["Inoperancia_Horas"]
                    .sum().sort_values(ascending=False).head(10).reset_index())
        eq_group["Equipamento"] = eq_group["Equipamento"].astype(str)
        fig_eq = px.bar(eq_group, x="Equipamento", y="Inoperancia_Horas",
                        text="Inoperancia_Horas",
                        color_discrete_sequence=[COR_ACENTO],
                        labels={"Inoperancia_Horas": "Inoperância em Horas"})

        # Customização visual (bordas arredondadas, fundo transparente, tooltip premium)
        fig_eq.update_traces(
            texttemplate="%{text:.0f}h",
            textposition="outside",
            hovertemplate="<b>Radar Série:</b> %{x}<br><b>Total Inoperância:</b> %{y:.1f} horas<extra></extra>",
            marker=dict(cornerradius=6)
        )
        _aplicar_tema(fig_eq)
        fig_eq.update_layout(
            margin=dict(l=10, r=10, t=30, b=10),
            xaxis=dict(showgrid=False, type="category", tickangle=-45),
            yaxis=dict(showgrid=False, showticklabels=False),
            height=360
        )
        st.plotly_chart(fig_eq, width="stretch", config={'displayModeBar': False, 'responsive': True})


def render_monthly_history(dff, meses_dict):
    """
    Gera e exibe o gráfico de histórico de inoperância agrupado por ano/mês.
    """
    st.markdown("#### 📅 Histórico de Inoperância por Mês")
    mes_group = (dff.groupby(["Ano", "Mes"])["Inoperancia_Horas"]
                 .sum().reset_index())
    mes_group["Mês Nome"] = mes_group["Mes"].map(meses_dict)
    mes_group["Período"] = mes_group["Mês Nome"] + "/" + mes_group["Ano"].astype(str).str[-2:]
    mes_group = mes_group.sort_values(["Ano", "Mes"])
    mes_group["Ano"] = mes_group["Ano"].astype(str)

    fig_mes = px.bar(mes_group, x="Período", y="Inoperancia_Horas",
                     color="Ano", barmode="group",
                     color_discrete_map=CORES_POR_ANO,
                     text="Inoperancia_Horas",
                     custom_data=["Ano"],
                     labels={"Inoperancia_Horas": "Inoperância em Horas"})

    fig_mes.update_traces(
        texttemplate="%{text:.0f}h",
        textposition="outside",
        hovertemplate="<b>Mês:</b> %{x}<br><b>Ano:</b> %{customdata[0]}<br><b>Inoperância:</b> %{y:.1f} horas<extra></extra>",
        marker=dict(cornerradius=6)
    )
    _aplicar_tema(fig_mes)
    fig_mes.update_layout(
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(showgrid=False, type="category"),
        yaxis=dict(showgrid=False, showticklabels=False),
        legend=dict(
            bgcolor="rgba(17, 24, 39, 0.6)",
            title="Ano",
            font=dict(color="#cbd5e1")
        ),
        height=320
    )
    st.plotly_chart(fig_mes, width="stretch", config={'displayModeBar': False, 'responsive': True})


def _sanitizar_csv(df_export):
    """Protege contra CSV Formula Injection (CWE-1236) prefixando com apóstrofo
    qualquer texto que comece com caracteres especiais interpretados pelo Excel."""
    df_clean = df_export.copy()
    caracteres_perigosos = ('=', '+', '-', '@', '\t', '\r')
    for col in df_clean.select_dtypes(include=['object', 'string']).columns:
        df_clean[col] = df_clean[col].astype(str).apply(
            lambda x: f"'{x}" if x.startswith(caracteres_perigosos) else x
        )
    return df_clean


def render_analytical_table(dff):
    """
    Renderiza a tabela analítica interativa e o botão para exportação em CSV.
    """
    st.markdown("#### 📋 Detalhe Analítico por Equipamento")

    # Agregação precisa tratando CEs combinados (ver _contar_ces_unicas)
    tabela = (dff.groupby(["Equipamento", "Locais", "Sentido"])
              .agg(CEs=("Numero_CE", _contar_ces_unicas), Horas=("Inoperancia_Horas", "sum"))
              .reset_index().sort_values("Horas", ascending=False)
              .rename(columns={"Equipamento": "Série", "Locais": "Local", "Horas": "Inoperância em Horas", "CEs": "Número de CE's"}))
    tabela["Inoperância em Horas"] = tabela["Inoperância em Horas"].round(1)

    # Exibe tabela analítica com HTML customizado para o hover dinâmico.
    # OBS.: to_html escapa o conteúdo por padrão (não passar escape=False) para
    # evitar injeção de HTML a partir dos dados da planilha.
    html_table = tabela.to_html(classes="premium-table", index=False, border=0, justify="left")
    st.markdown(f'<div class="premium-table-container">{html_table}</div><br>', unsafe_allow_html=True)

    # Botão de exportação protegido contra CSV Injection
    tabela_csv = _sanitizar_csv(tabela)
    csv_buffer = tabela_csv.to_csv(index=False).encode('utf-8-sig')
    st.download_button(
        label="📥 Exportar Tabela Analítica (CSV)",
        data=csv_buffer,
        file_name="inoperancia_radares_filtrado.csv",
        mime="text/csv",
        key="btn_export_csv"
    )

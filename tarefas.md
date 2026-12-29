# Tarefas

> Registro do que já foi entregue e de possíveis próximos passos identificados no código.

## ✅ Concluído

- [x] Carga híbrida de dados: CSV local (2024/2025) + Google Sheets (2026) com fallback.
- [x] Validação de planilha privada (checagem de 4 colunas).
- [x] Cache com `ttl=600` + botão de atualização manual.
- [x] Normalização de dados (datas BR, horas, limpeza de IDs, merge com locais).
- [x] Contagem de CEs tratando valores combinados por `|` e distintos por ano.
- [x] Cards de métricas (CEs, inoperância acumulada, equipamentos, média).
- [x] Gráfico Top 10 CEs por impacto.
- [x] Ranking de equipamentos mais inoperantes.
- [x] Histórico mensal comparando anos.
- [x] Tabela analítica com hover premium.
- [x] Exportação CSV da tabela filtrada (`utf-8-sig`).
- [x] Filtros por ano, equipamento (com endereço) e exibição de sentido.
- [x] Tema escuro + CSS modularizado (glassmorphism, fonte Outfit).
- [x] README com guia de instalação e execução.

## 🛠️ Revisão de código aplicada (2026-10-15)

- [x] **Robustez de caminhos:** CSVs e assets resolvidos via `Path(__file__)` — roda de qualquer diretório.
- [x] **Consistência do Top 10 CEs:** passou a explodir CEs combinadas por `|`.
- [x] **Botão de download:** `key` estável, sem `uuid` aleatório por rerun.
- [x] **Duplicação removida:** helpers de contagem de CE e de tema de gráfico em `components.py`.
- [x] **Imports não usados removidos** e versões fixadas em `requirements.txt`.
- [x] **Aviso de datas inválidas** na sidebar.

## 📅 Virada para 2027 (2026-12-29)

- [x] Planilha de 2027 ligada online (aba `BD_Looker`). Ainda sem CSV de reserva, que é exportado no fechamento do ano.
- [x] "2026" fixo no código substituído pela configuração `FONTES_POR_ANO`; cores em `CORES_POR_ANO`.
- [x] Proteção contra planilha de ano novo criada como cópia de outro ano.
- [x] Deduplicação de série repetida no cadastro de locais (radar 810 tinha as horas contadas em dobro).
- [x] **Aba `BD_Looker` de 2027 limpa** (2026-12-29) pelo botão "Painel Looker Studio": os meses estavam vazios, então a aba ficou vazia e o app mostra "ainda sem registros".
- [ ] **Conferir a leitura quando os primeiros registros de 2027 forem compilados**: o botão deixou a aba sem nenhuma linha, nem o cabeçalho. Se o script escrever os dados sem cabeçalho, o app usaria o primeiro registro como cabeçalho e o perderia.
- [x] **Radar 810 corrigido em `Controle_de_CE_-_locais.csv`**: cadastro único, "Av. Nossa Senhora de Fátima defronte nº 400".
- [ ] **Fechar 2026** quando o ano acabar: exportar o CSV final (o fallback local está desatualizado, com 399 linhas contra 713 online) e remover a chave `planilha` de 2026 em `FONTES_POR_ANO`.

## 🔜 Possíveis próximos passos (sugestões)

> Não são pendências obrigatórias — são oportunidades observadas no código.

- [ ] **Teste da integração online:** validar comportamento quando a planilha muda de estrutura ou fica temporariamente fora do ar.
- [ ] **Filtro por mês/período:** hoje o filtro é por ano e equipamento; um recorte por mês poderia ajudar análises pontuais.
- [ ] **Indicador de última atualização:** mostrar data/hora da última carga dos dados online.
- [ ] **Documentar o formato das planilhas de origem** para quem for manter os dados.

## 📌 Observações de manutenção

- A aplicação deve ser executada a partir da pasta `bd_ce` (caminhos relativos).
- O ID da planilha está em `utils/data_loader.py` (`SPREADSHEET_ID`).
- A planilha de 2026 precisa estar compartilhada como "Qualquer pessoa com o link pode ler".

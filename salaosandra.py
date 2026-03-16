import streamlit as st
import pandas as pd
import os
from datetime import datetime
import segno  # Se der erro aqui, instale com: pip install segno
from io import BytesIO


def carregar_senha():
    if os.path.exists("senha_config.txt"):
        with open("senha_config.txt", "r", encoding="utf-8") as f:
            return f.read().strip()
    return "selfcolor"  # Senha inicial padrão


# Função para ler o recado salvo no arquivo
def carregar_recado():
    if os.path.exists("recado_config.txt"):
        with open("recado_config.txt", "r", encoding="utf-8") as f:
            return f.read()
    return "Prezada cliente, evite atrasos. Tolerância máxima de 10 minutos. Em caso de imprevistos, nos avise!"


# Inicializa o estado com o texto que estiver gravado no arquivo
if "recado_adm" not in st.session_state:
    st.session_state.recado_adm = carregar_recado()

if "resumo_final" not in st.session_state:
    st.session_state.resumo_final = {}


def gerar_payload_pix(chave, valor, nome, cidade):
    # Formata o valor com 2 casas decimais
    valor_str = f"{valor:.2f}"

    # Montagem do Payload seguindo o padrão EMV
    payload = "000201010212"
    payload += f"26{len(chave)+22:02}0014BR.GOV.BCB.PIX01{len(chave):02}{chave}"
    payload += "52040000"
    payload += f"530398654{len(valor_str):02}{valor_str}"
    payload += "5802BR"
    payload += f"59{len(nome[:25]):02}{nome[:25].upper()}"
    payload += f"60{len(cidade[:15]):02}{cidade[:15].upper()}"
    payload += "62070503***6304"

    # Cálculo do CRC16-CCITT (O "Coração" do PIX)
    crc = 0xFFFF
    for char in payload:
        crc ^= ord(char) << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF

    return payload + f"{crc:04X}"


# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Studio Bolzon", layout="wide", page_icon="💅")


# --- 1. FUNÇÕES DE BANCO DE DADOS (AGENDAMENTOS) ---
def carregar_dados():
    if not os.path.isfile("agendamentos.csv"):
        return pd.DataFrame()
    try:
        return pd.read_csv("agendamentos.csv", sep=";", encoding="utf-8-sig")
    except:
        return pd.DataFrame()


def salvar_final(nome, servico, total_item, data_a, hora_a, tipo_icone):
    arquivo = "agendamentos.csv"
    novo = {
        "Cliente": nome.upper().strip(),
        "Data_Agendada": data_a.strftime("%d/%m/%Y"),
        "Hora_Agendada": hora_a,
        "Servico": servico,
        "Preco_Item": f"R$ {total_item:.2f}",
        "Icone": tipo_icone,
    }
    df_novo = pd.DataFrame([novo])
    if not os.path.isfile(arquivo):
        df_novo.to_csv(arquivo, index=False, sep=";", encoding="utf-8-sig")
    else:
        df_novo.to_csv(
            arquivo, mode="a", index=False, header=False, sep=";", encoding="utf-8-sig"
        )


# --- 2. FUNÇÕES DE BANCO DE DADOS (CATÁLOGO DE SERVIÇOS) ---
def carregar_servicos():
    arquivo = "servicos_config.csv"
    if not os.path.isfile(arquivo):
        dados = [
            {"Icone": "👋", "Servico": "Mão (Normal)", "Preco": 38.0, "Minutos": 60},
            {
                "Icone": "👋",
                "Servico": "Mão com Francesinha",
                "Preco": 41.0,
                "Minutos": 75,
            },
            {"Icone": "👣", "Servico": "Pé com Botinha", "Preco": 40.0, "Minutos": 60},
            {
                "Icone": "👣",
                "Servico": "Plástica dos Pés",
                "Preco": 120.0,
                "Minutos": 90,
            },
        ]
        df = pd.DataFrame(dados)
        df.to_csv(arquivo, index=False, sep=";", encoding="utf-8-sig")
        return df

    df = pd.read_csv(arquivo, sep=";", encoding="utf-8-sig")
    if "Minutos" not in df.columns:
        df["Minutos"] = 60
        df.to_csv(arquivo, index=False, sep=";", encoding="utf-8-sig")
    return df


def salvar_servicos(df):
    df.to_csv("servicos_config.csv", index=False, sep=";", encoding="utf-8-sig")


# --- 3. FUNÇÕES DE GRADE SEMANAL (ORGANIZADA) ---
def carregar_grade_semanal():
    arquivo = "grade_semanal_bolzon.csv"
    dias = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
    horas_base = [
        "08:00",
        "08:30",
        "09:00",
        "09:30",
        "10:00",
        "10:30",
        "11:00",
        "13:00",
        "13:30",
        "14:00",
        "14:30",
        "15:00",
        "15:30",
        "16:00",
        "16:30",
        "17:00",
    ]

    if not os.path.isfile(arquivo):
        dados = []
        for d in dias:
            for h in horas_base:
                status = False if d in ["Segunda", "Domingo"] else True
                dados.append({"Dia": d, "Hora": h, "Ativo": status, "Tipo": "Mão"})
                dados.append({"Dia": d, "Hora": h, "Ativo": status, "Tipo": "Pé"})
        df = pd.DataFrame(dados)
        df.to_csv(arquivo, index=False, sep=";", encoding="utf-8-sig")
        return df

    df = pd.read_csv(arquivo, sep=";", encoding="utf-8-sig")
    # ORDENAÇÃO AUTOMÁTICA: Garante que 06:40 apareça antes de 08:00
    df = df.sort_values(by="Hora")
    return df


def salvar_grade_semanal(df):
    df.to_csv("grade_semanal_bolzon.csv", index=False, sep=";", encoding="utf-8-sig")


# --- ESTILO CSS ---
st.markdown(
    """
    <style>
    .total-box { background-color: #ffe6f0; padding: 20px; border-radius: 10px; text-align: center; color: #d63384; font-weight: bold; font-size: 24px; margin-bottom: 10px; }
    .stButton > button { border-radius: 20px; }
    .stElementContainer a {
        background-color: #25d366 !important; color: white !important; border-radius: 20px !important;
        text-decoration: none !important; display: flex !important; justify-content: center !important;
        padding: 10px !important; font-weight: bold !important; height: 45px !important;
    }
    [data-testid="stImage"] { display: flex; justify-content: center; margin-bottom: 20px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- INICIALIZAÇÃO DE ESTADOS ---
if "pagina" not in st.session_state:
    st.session_state.pagina = "servicos"
if "h_mao" not in st.session_state:
    st.session_state.h_mao = None
if "h_pe" not in st.session_state:
    st.session_state.h_pe = None
if "adm_logado" not in st.session_state:
    st.session_state.adm_logado = False

# --- NOVOS CAMPOS PARA O PAGAMENTO ---
if "temp_nome" not in st.session_state:
    st.session_state.temp_nome = ""
if "temp_total" not in st.session_state:
    st.session_state.temp_total = 0.0
if "temp_data_alvo" not in st.session_state:
    st.session_state.temp_data_alvo = None

# --- SIDEBAR (MODO ADM) ---
with st.sidebar:
    # O título e a etiqueta do campo de senha ficam escondidos
    if not st.session_state.adm_logado:
        # label_visibility="collapsed" faz o nome "Senha ADM" sumir totalmente
        senha = st.text_input(
            " ",
            type="password",
            label_visibility="collapsed",
            placeholder="Digite o código...",
        )

        if senha == carregar_senha():
            st.session_state.adm_logado = True
            st.rerun()
    else:
        st.success("🟢 Modo Edição Ativo")

        # Daqui para baixo seu código continua igual...
        with st.expander("🔑 Alterar Senha ADM"):
            nova_senha_input = st.text_input("Nova Senha:", type="password")
            if st.button("Salvar Nova Senha"):
                if nova_senha_input:
                    with open("senha_config.txt", "w", encoding="utf-8") as f:
                        f.write(nova_senha_input)
                    st.success("Senha alterada com sucesso!")
                    st.rerun()

        # --- AJUSTAR GRADE SEMANAL COM OPÇÃO DE APAGAR ---
        with st.expander("📅 Ajustar ou Apagar Horários"):
            df_g = carregar_grade_semanal()
            tipo_edit = st.selectbox("Configurar horários de:", ["Mão", "Pé"])
            dia_edit = st.selectbox(
                "Dia da Semana:",
                ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"],
            )

            st.write(f"**Horários para {dia_edit} ({tipo_edit}):**")
            mask = (df_g["Dia"] == dia_edit) & (df_g["Tipo"] == tipo_edit)
            indices = df_g[mask].index

            for idx in indices:
                c1, c2, c3 = st.columns([1, 3, 1])
                h_val = df_g.at[idx, "Hora"]

                # Checkbox para Ativar/Desativar
                check_val = bool(df_g.at[idx, "Ativo"])
                df_g.at[idx, "Ativo"] = c1.checkbox(
                    "", value=check_val, key=f"chk_{idx}"
                )

                c2.text(f"Horário: {h_val}")

                # Botão de Lixeira para APAGAR o horário da lista permanentemente
                if c3.button("🗑️", key=f"del_h_{idx}"):
                    hora_alvo = df_g.at[idx, "Hora"]
                    # Remove esse horário de todos os dias para manter a lista limpa
                    df_g = df_g[df_g["Hora"] != hora_alvo]
                    salvar_grade_semanal(df_g)
                    st.success(f"Horário {hora_alvo} removido!")
                    st.rerun()

            if st.button("💾 Salvar Alterações na Grade"):
                salvar_grade_semanal(df_g)
                st.success("Salvo com sucesso!")

            st.divider()
            st.write("**➕ Incluir NOVO horário na lista:**")
            v_novo_h = st.text_input("HH:MM (Ex: 06:40)", key="new_h_input")
            if st.button("Adicionar este horário"):
                if len(v_novo_h) == 5 and ":" in v_novo_h:
                    d_lista = [
                        "Segunda",
                        "Terça",
                        "Quarta",
                        "Quinta",
                        "Sexta",
                        "Sábado",
                        "Domingo",
                    ]
                    n_dados = []
                    for d in d_lista:
                        n_dados.append(
                            {"Dia": d, "Hora": v_novo_h, "Ativo": True, "Tipo": "Mão"}
                        )
                        n_dados.append(
                            {"Dia": d, "Hora": v_novo_h, "Ativo": True, "Tipo": "Pé"}
                        )
                    df_g = pd.concat([df_g, pd.DataFrame(n_dados)], ignore_index=True)
                    salvar_grade_semanal(df_g)
                    st.rerun()

        # --- SEÇÃO: EDITAR CATÁLOGO DE SERVIÇOS ---
        with st.expander("🛠️ Editar Catálogo de Serviços"):
            df_s = carregar_servicos()

            # --- PARTE QUE FALTA: CAMPOS PARA ADICIONAR ---
            st.write("**➕ Adicionar Novo Serviço:**")
            n_nome = st.text_input("Nome do Serviço:", key="add_n")
            c_p, c_t = st.columns(2)
            n_preco = c_p.number_input(
                "Preço (R$):", min_value=0.0, step=1.0, key="add_p"
            )
            n_tempo = c_t.number_input(
                "Duração (Min):", min_value=10, step=5, value=60, key="add_t"
            )
            n_tipo = st.selectbox("Tipo:", ["👋 Mão", "👣 Pé"], key="add_tp")

            if st.button("➕ Confirmar Inclusão", use_container_width=True):
                if n_nome:
                    ic = "👋" if "Mão" in n_tipo else "👣"
                    novo_df = pd.DataFrame(
                        [
                            {
                                "Icone": ic,
                                "Servico": n_nome,
                                "Preco": n_preco,
                                "Minutos": n_tempo,
                            }
                        ]
                    )
                    df_s = pd.concat([df_s, novo_df], ignore_index=True)
                    salvar_servicos(df_s)
                    st.success("Adicionado!")
                    st.rerun()

            st.divider()  # Linha para separar os campos da lista abaixo

            # --- LISTA DE SERVIÇOS ATUAIS (O QUE JÁ TINHA NA FOTO) ---
            st.write("**📋 Serviços Atuais:**")
            for idx, row in df_s.iterrows():
                c_txt, c_del = st.columns([4, 1])
                c_txt.caption(
                    f"{row['Icone']} {row['Servico']} - R$ {row['Preco']:.2f}"
                )
                if c_del.button("🗑️", key=f"del_serv_{idx}"):
                    df_s = df_s.drop(idx)
                    salvar_servicos(df_s)
                    st.rerun()
        # --- NOVO: EDITAR RECADO DO RESUMO ---
        with st.expander("📝 Editar Recado de Confirmação"):
            novo_recado = st.text_area(
                "Texto do Recado:", value=st.session_state.recado_adm, height=100
            )
            if st.button("Salvar Novo Recado"):
                st.session_state.recado_adm = novo_recado
                # SALVA NO ARQUIVO FÍSICO (HD) - Veja os espaços no começo da linha:
                with open("recado_config.txt", "w", encoding="utf-8") as f:
                    f.write(novo_recado)
                st.success("Recado salvo permanentemente! ✅")

            st.divider()
            st.write("**Adicionar Novo:**")
            n_nome = st.text_input("Nome do Serviço:")
            n_preco = st.number_input("Preço (R$):", min_value=0.0, step=1.0)
            n_tempo = st.number_input(
                "Duração (Minutos):", min_value=10, step=5, value=60
            )
            n_tipo = st.selectbox("Tipo:", ["👋 Mão", "👣 Pé"])

            if st.button("➕ Confirmar Inclusão"):
                if n_nome:
                    ic = "👋" if "Mão" in n_tipo else "👣"
                    novo_df = pd.DataFrame(
                        [
                            {
                                "Icone": ic,
                                "Servico": n_nome,
                                "Preco": n_preco,
                                "Minutos": n_tempo,
                            }
                        ]
                    )
                    df_s = pd.concat([df_s, novo_df], ignore_index=True)
                    salvar_servicos(df_s)
                    st.rerun()

        st.divider()
        data_adm = st.date_input("📅 Ver Agendamentos de:", value=datetime.now())
        dia_str = data_adm.strftime("%d/%m/%Y")
        df_adm = carregar_dados()

        if not df_adm.empty and "Cliente" in df_adm.columns:
            vendas_dia = df_adm[df_adm["Data_Agendada"] == dia_str]
            if not vendas_dia.empty:
                for cliente in vendas_dia["Cliente"].unique():
                    with st.expander(f"👤 {cliente}", expanded=True):
                        dados_c = vendas_dia[vendas_dia["Cliente"] == cliente]
                        total_c = 0.0
                        for idx, row in dados_c.iterrows():
                            c1, c2 = st.columns([4, 1])
                            c1.markdown(f"🔷 {row['Icone']} {row['Servico']}")
                            c1.caption(
                                f"[{row['Hora_Agendada']}] | {row['Preco_Item']}"
                            )
                            v_item = float(
                                row["Preco_Item"].replace("R$ ", "").replace(",", ".")
                            )
                            total_c += v_item
                            if c2.button("🗑️", key=f"del_age_{idx}"):
                                df_full = carregar_dados().drop(idx)
                                df_full.to_csv(
                                    "agendamentos.csv",
                                    index=False,
                                    sep=";",
                                    encoding="utf-8-sig",
                                )
                                st.rerun()
                        st.markdown(f"💰 **Total: R$ {total_c:.2f}**")
            else:
                st.info("Sem agendamentos.")

        if st.button("Sair do Modo ADM"):
            st.session_state.adm_logado = False
            st.rerun()
            # --- NOVO CAMPO: COPIAR LINK ---
        st.divider()
        st.write("🔗 **Link para enviar às clientes:**")
        # Substitua pelo seu link oficial do Ngrok
        link_cliente = "https://studio-bolzon.ngrok-free.app"
        st.code(link_cliente, language="text")
        st.caption("Clique no ícone à direita da caixa acima para copiar")
        # -------------------------------

# --- TELA 1: SERVIÇOS ---
if st.session_state.pagina == "servicos":
    if os.path.exists("logo.png"):
        st.image("logo.png", width=300)
    st.markdown(
        "<h1 style='text-align: center;'>Studio Bolzon</h1>", unsafe_allow_html=True
    )

    df_servicos = carregar_servicos()
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("👋 Mãos")
        maos = df_servicos[df_servicos["Icone"] == "👋"]
        lista_m = ["Nenhuma"] + [
            f"{r['Servico']} - R$ {r['Preco']:.2f}" for _, r in maos.iterrows()
        ]
        op_m = st.radio("Escolha:", lista_m, key="m_radio")
    with c2:
        st.subheader("👣 Pés")
        pes = df_servicos[df_servicos["Icone"] == "👣"]
        lista_p = ["Nenhuma"] + [
            f"{r['Servico']} - R$ {r['Preco']:.2f}" for _, r in pes.iterrows()
        ]
        op_p = st.radio("Escolha:", lista_p, key="p_radio")

    st.write("---")
    st.subheader("✨ Adicional")
    ad_chinelo = st.checkbox("🩴 Adicionar Chinelo (+ R$ 6,00)")

    total = 0.0
    if op_m != "Nenhuma":
        n_m = op_m.split(" - R$")[0]
        total += df_servicos.loc[df_servicos["Servico"] == n_m, "Preco"].values[0]
    if op_p != "Nenhuma":
        n_p = op_p.split(" - R$")[0]
        total += df_servicos.loc[df_servicos["Servico"] == n_p, "Preco"].values[0]
    if ad_chinelo:
        total += 6.0

    st.markdown(
        f'<div class="total-box">Total: R$ {total:,.2f}</div>', unsafe_allow_html=True
    )
    st.link_button(
        "📞 Podologia e Pacotes",
        "https://wa.me/5545991093736",
        use_container_width=True,
    )

    if st.button("PRÓXIMO: HORÁRIOS ➡️", use_container_width=True, type="primary"):
        st.session_state.temp_total = total
        st.session_state.temp_m, st.session_state.temp_p = op_m, op_p
        st.session_state.temp_chinelo = ad_chinelo
        st.session_state.pagina = "horarios"
        st.rerun()

# --- TELA 2: HORÁRIOS (RESOLUÇÃO PROFISSIONAL) ---
elif st.session_state.pagina == "horarios":
    from datetime import timedelta  # Necessário para cálculo preciso de tempo

    st.markdown(
        "<h1 style='text-align: center;'>Escolha seu horário</h1>",
        unsafe_allow_html=True,
    )
    if st.button("⬅️ Voltar"):
        st.session_state.pagina = "servicos"
        st.rerun()

    data_alvo = st.date_input(
        "Para quando?", value=datetime.now(), min_value=datetime.now()
    )
    d_pt = {
        "Monday": "Segunda",
        "Tuesday": "Terça",
        "Wednesday": "Quarta",
        "Thursday": "Quinta",
        "Friday": "Sexta",
        "Saturday": "Sábado",
        "Sunday": "Domingo",
    }
    dia_semana_nome = d_pt[data_alvo.strftime("%A")]

    df_agendados = carregar_dados()
    df_servicos = carregar_servicos()
    df_grade = carregar_grade_semanal()
    dia_sel = data_alvo.strftime("%d/%m/%Y")

    # 1. LISTA MESTRE DE REFERÊNCIA
    horas_ref = sorted(df_grade["Hora"].unique().tolist())

    ocupados_no_arquivo = []
    bloqueio_ao_vivo = []

    # 2. BLOQUEIO DOS AGENDAMENTOS EXISTENTES (Cálculo por Hora Final)
    if not df_agendados.empty:
        vendas_dia = df_agendados[df_agendados["Data_Agendada"] == dia_sel]
        for _, row in vendas_dia.iterrows():
            h_ini_str = row["Hora_Agendada"]
            m_serv = df_servicos[df_servicos["Servico"] == row["Servico"]]

            if not m_serv.empty:
                duracao = int(m_serv["Minutos"].values[0])
                h_ini_dt = datetime.strptime(h_ini_str, "%H:%M")
                h_fim_dt = h_ini_dt + timedelta(minutes=duracao)

                # Bloqueia apenas se: Início <= Horário da Grade < Fim
                for h_grade in horas_ref:
                    h_grade_dt = datetime.strptime(h_grade, "%H:%M")
                    if h_ini_dt <= h_grade_dt < h_fim_dt:
                        ocupados_no_arquivo.append(h_grade)

    # 3. BLOQUEIO "AO VIVO" (Sincroniza seleção atual na tela)
    selecoes_atuais = [
        (st.session_state.h_mao, st.session_state.temp_m),
        (st.session_state.h_pe, st.session_state.temp_p),
    ]

    for h_sel, s_sel in selecoes_atuais:
        if h_sel and s_sel != "Nenhuma":
            s_nome = s_sel.split(" - R$")[0]
            m_s = df_servicos[df_servicos["Servico"] == s_nome]
            if not m_s.empty:
                duracao_viva = int(m_s["Minutos"].values[0])
                h_sel_dt = datetime.strptime(h_sel, "%H:%M")
                h_fim_viva = h_sel_dt + timedelta(minutes=duracao_viva)

                for h_grade in horas_ref:
                    h_grade_dt = datetime.strptime(h_grade, "%H:%M")
                    if h_sel_dt <= h_grade_dt < h_fim_viva:
                        bloqueio_ao_vivo.append(h_grade)

    # 4. UNIFICAÇÃO
    todos_bloqueados = list(set(ocupados_no_arquivo + bloqueio_ao_vivo))

    cm, cp = st.columns(2)

    # Função auxiliar para desenhar colunas e evitar repetição
    def desenhar_coluna(tipo, servico_escolhido, chave_estado, outra_chave):
        st.subheader(tipo)
        if servico_escolhido == "Nenhuma":
            st.info("Não selecionado")
            return

        tipo_limpo = tipo.replace("👋 ", "").replace("👣 ", "")
        h_dia = sorted(
            df_grade[
                (df_grade["Dia"] == dia_semana_nome)
                & (df_grade["Tipo"] == tipo_limpo)
                & (df_grade["Ativo"] == True)
            ]["Hora"].tolist()
        )

        if not h_dia:
            st.warning("Fechado")

        for h in h_dia:
            # Bloqueio total: se profissional ocupada ou se outra coluna selecionou o mesmo horário
            bloq = (h in todos_bloqueados) or (st.session_state[outra_chave] == h)
            sel = st.session_state[chave_estado] == h

            if bloq and not sel:
                st.button(
                    f"🔒 {h}",
                    key=f"L_{tipo}_{h}",
                    disabled=True,
                    use_container_width=True,
                )
            else:
                if st.button(
                    f"{h}",
                    key=f"B_{tipo}_{h}",
                    use_container_width=True,
                    type="primary" if sel else "secondary",
                ):
                    st.session_state[chave_estado] = h if not sel else None
                    st.rerun()

    with cm:
        desenhar_coluna("👋 Mão", st.session_state.temp_m, "h_mao", "h_pe")
    with cp:
        desenhar_coluna("👣 Pé", st.session_state.temp_p, "h_pe", "h_mao")

    st.divider()
    nome = st.text_input("Qual seu nome?")

    if st.button("IR PARA PAGAMENTO 💳", use_container_width=True, type="primary"):
        if nome and (st.session_state.h_mao or st.session_state.h_pe):
            st.session_state.temp_nome = nome.upper().strip()
            st.session_state.temp_data_alvo = data_alvo
            st.session_state.pagina = "pagamento"
            st.rerun()  # O código da Tela 2 DEVE parar aqui!
        else:
            st.error("⚠️ Digite seu nome e escolha um horário!")

# --- TELA 3: PAGAMENTO (VERSÃO CORRIGIDA) ---
elif st.session_state.pagina == "pagamento":
    c1, c2, c3 = st.columns([0.5, 2, 0.5])
    with c2:
        if os.path.exists("logo.png"):
            st.image("logo.png", use_container_width=True)

    st.markdown(f"### 💖 Quase lá, {st.session_state.temp_nome}!")

    # Usa a função para gerar o código real baseado no valor total do carrinho
    pix_cod = gerar_payload_pix(
        "+5545991093736", st.session_state.temp_total, "STUDIO BOLZON", "CEU AZUL"
    )

    # Gera o QR Code usando a biblioteca segno (como no seu antigo)
    qr = segno.make(pix_cod, error="M")
    buf = BytesIO()
    qr.save(buf, kind="png", scale=10)
    buf.seek(0)

    st.image(buf, caption="Aponte a câmera do seu banco aqui", width=350)
    st.text_input("Código PIX Copia e Cola:", value=pix_cod)

    st.markdown("---")

    # 1. Prepara os dados
    data_formatada = st.session_state.temp_data_alvo.strftime("%d/%m/%Y")
    msg = f"Oi! Sou a {st.session_state.temp_nome}. Fiz o PIX de R${st.session_state.temp_total:.2f} para o dia {data_formatada}. Segue o comprovante!"
    link_zap = f"https://wa.me/5545991093736?text={msg.replace(' ', '%20')}"

    # 2. BOTÃO DO WHATSAPP (Apenas este!)
    # Usamos st.write com o link para o CSS aplicar o estilo verde
    st.markdown(
        f'<a href="{link_zap}" target="_blank">🟢 1º CLIQUE AQUI: ENVIAR COMPROVANTE</a>',
        unsafe_allow_html=True,
    )

    st.write("")  # Espaçamento

    # 3. CHECKBOX E BOTÃO FINAL
    confirmou = st.checkbox("Já enviei o comprovante no WhatsApp da profissional")

    if confirmou:
        if st.button(
            "2º CLIQUE AQUI: FINALIZAR AGENDAMENTO ✅",
            type="primary",
            use_container_width=True,
        ):
            nome = st.session_state.temp_nome
            data_alvo = st.session_state.temp_data_alvo
            df_servicos = carregar_servicos()

            # Salva os dados no CSV (Mão, Pé e Chinelo)
            if st.session_state.h_mao and st.session_state.temp_m != "Nenhuma":
                s_n = st.session_state.temp_m.split(" - R$")[0]
                pr = df_servicos[df_servicos["Servico"] == s_n]["Preco"].values[0]
                salvar_final(nome, s_n, pr, data_alvo, st.session_state.h_mao, "👋")

            if st.session_state.h_pe and st.session_state.temp_p != "Nenhuma":
                s_n = st.session_state.temp_p.split(" - R$")[0]
                pr = df_servicos[df_servicos["Servico"] == s_n]["Preco"].values[0]
                salvar_final(nome, s_n, pr, data_alvo, st.session_state.h_pe, "👣")

            if st.session_state.temp_chinelo:
                h_f = (
                    st.session_state.h_mao
                    if st.session_state.h_mao
                    else st.session_state.h_pe
                )
                salvar_final(nome, "Adicional Chinelo", 6.0, data_alvo, h_f, "🩴")

            # --- PREPARA O RESUMO PARA A PRÓXIMA TELA ---
            st.session_state.resumo_final = {
                "cliente": nome,
                "data": data_alvo.strftime("%d/%m/%Y"),
                "mao": st.session_state.h_mao,
                "pe": st.session_state.h_pe,
                "total": st.session_state.temp_total,
            }

            st.session_state.pagina = "resumo"  # Pula para a tela de resumo
            st.rerun()
            # --- TELA 4: RESUMO FINAL ---
elif st.session_state.pagina == "resumo":
    st.markdown(
        "<h1 style='text-align: center;'>🗓️ Agendamento Confirmado!</h1>",
        unsafe_allow_html=True,
    )

    res = st.session_state.resumo_final

    # Pegar o dia da semana
    from datetime import datetime

    data_obj = datetime.strptime(res["data"], "%d/%m/%Y")
    dias_pt = [
        "Segunda-feira",
        "Terça-feira",
        "Quarta-feira",
        "Quinta-feira",
        "Sexta-feira",
        "Sábado",
        "Domingo",
    ]
    dia_semana = dias_pt[data_obj.weekday()]

    st.write(f"### Tudo certo, {res['cliente']}!")

    col1, col2 = st.columns(2)
    with col1:
        st.info(f"**📅 Data:**\n\n{res['data']} ({dia_semana})")
        st.success(f"**💰 Valor Total:**\n\nR$ {res['total']:.2f}")

    with col2:
        if res["mao"]:
            st.warning(f"**💅 Horário Mão:**\n\n{res['mao']}")
        if res["pe"]:
            st.warning(f"**👣 Horário Pé:**\n\n{res['pe']}")

    st.divider()

    # O Recado que tu escreveste na Sidebar aparece aqui:
    st.error(
        f"""
        ⚠️ **AVISO DO STUDIO:**
        
        {st.session_state.recado_adm}
    """
    )

    if st.button("VOLTAR AO INÍCIO 🏠", use_container_width=True):
        st.session_state.h_mao = st.session_state.h_pe = None
        st.session_state.temp_total = 0.0
        st.session_state.pagina = "servicos"
        st.rerun()

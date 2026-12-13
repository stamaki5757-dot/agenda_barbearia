from datetime import datetime
import urllib.parse
import pandas as pd
import streamlit as st
from supabase import Client, create_client
from zoneinfo import ZoneInfo



st.set_page_config(
    page_title="Agendamento Barbearia", page_icon="✂️", layout="centered"
)

# --- CONFIGURAÇÕES ---
SENHA_BARBEIRO = "admin123"
WHATSAPP_BARBEARIA = "5511910821946"  # DDI + DDD + Número (somente números)

# --- CONEXÃO COM SUPABASE ---
@st.cache_resource
def init_supabase() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

supabase = init_supabase()

def carregar_dados():
  resposta = supabase.table("agendamentos").select("*").execute()
  if resposta.data:
    return pd.DataFrame(resposta.data)
  return pd.DataFrame(
      columns=[
          "id",
          "data",
          "horario",
          "cliente",
          "telefone",
          "servico",
          "barbeiro",
      ]
  )

def salvar_agendamento(data, horario, cliente, telefone, servico, barbeiro):
  dados = {
      "data": str(data),
      "horario": horario,
      "cliente": cliente,
      "telefone": telefone,
      "servico": servico,
      "barbeiro": barbeiro,
  }
  supabase.table("agendamentos").insert(dados).execute()

def cancelar_agendamento(id_agendamento):
  supabase.table("agendamentos").delete().eq("id", id_agendamento).execute()


#---------------------------------------------------------------------------------------------
#---------------------------------------------------------------------------------------------
# --- INTERFACE ---
st.title("✂️ Barbearia - Agendamento")

# Verifica se "?admin=1" está na URL
modo_barbeiro = st.query_params.get("admin") == "1"

if not modo_barbeiro:
    # === TELA EXCLUSIVA DO CLIENTE (ACESSO PADRÃO) ===
    barbeiro = st.selectbox("Escolha o Profissional", ["João", "Carlos", "Marcos"])
    servico = st.selectbox(
        "Serviço",
        ["Corte (R$ 40)", "Barba (R$ 30)", "Corte + Barba (R$ 60)"],
    )
    data = st.date_input("Data", min_value=datetime.today())

    df_atual = carregar_dados()
    todos_horarios = [
        "09:00", "10:00", "11:00", "14:00",
        "15:00", "16:00", "17:00", "18:00",
    ]

    if not df_atual.empty:
        ocupados = df_atual[
            (df_atual["data"] == str(data)) & (df_atual["barbeiro"] == barbeiro)
        ]["horario"].tolist()
    else:
        ocupados = []

    horarios_livres = [h for h in todos_horarios if h not in ocupados]

    if not horarios_livres:
        st.warning("Sem horários disponíveis para este profissional nesta data.")
    else:
        with st.form("form_agendamento", clear_on_submit=True):
            horario = st.selectbox("Horários disponíveis", horarios_livres)
            cliente = st.text_input("Seu Nome")
            telefone = st.text_input("Seu WhatsApp (com DDD)")

            confirmar = st.form_submit_button("Confirmar Agendamento")

            if confirmar:
                if not cliente.strip() or not telefone.strip():
                    st.error("Por favor, preencha seu nome e WhatsApp.")
                else:
                    salvar_agendamento(
                        data, horario, cliente, telefone, servico, barbeiro
                    )
                    data_formatada = data.strftime("%d/%m/%Y")
                    st.success(f"Agendado para {data_formatada} às {horario}!")

                    mensagem = (
                        f"Olá! Acabei de agendar um horário:\n"
                        f"*Cliente:* {cliente}\n"
                        f"*Profissional:* {barbeiro}\n"
                        f"*Serviço:* {servico}\n"
                        f"*Data:* {data_formatada} às {horario}"
                    )
                    link_wa = f"https://wa.me/{WHATSAPP_BARBEARIA}?text={urllib.parse.quote(mensagem)}"

                    st.link_button(
                        "📲 Enviar comprovante no WhatsApp",
                        link_wa,
                        use_container_width=True,
                    )

else:
    # === TELA EXCLUSIVA DO BARBEIRO (?admin=1) ===
    st.subheader("Área Restrita do Barbeiro")
    
    if "logado" not in st.session_state:
        st.session_state.logado = False

    if not st.session_state.logado:
        senha_digitada = st.text_input("Senha de acesso", type="password")
        if st.button("Entrar"):
            if senha_digitada == SENHA_BARBEIRO:
                st.session_state.logado = True
                st.rerun()
            else:
                st.error("Senha incorreta.")
    else:
        col1, col2 = st.columns([3, 1])
        col1.subheader("Agenda Confirmada")
        if col2.button("Sair"):
            st.session_state.logado = False
            st.rerun()
    
        df_agenda = carregar_dados()
        
        # --- OCULTAR DATAS PASSADAS (HORÁRIO DE BRASÍLIA) ---
        hoje_str = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%Y-%m-%d")
        if not df_agenda.empty:
            df_agenda = df_agenda[df_agenda["data"] >= hoje_str]

        if df_agenda.empty:
            st.info("Nenhum horário marcado de hoje em diante.")
        else:
            # --- FILTRO POR BARBEIRO ---
            filtro_barbeiro = st.selectbox(
                "Filtrar por Profissional",
                ["Todos", "João", "Carlos", "Marcos"],
            )

        if df_agenda.empty:
            st.info("Nenhum horário marcado no momento.")
        else:
            # --- NOVO FILTRO POR BARBEIRO ---
            filtro_barbeiro = st.selectbox(
                "Filtrar por Profissional",
                ["Todos", "João", "Carlos", "Marcos"],
            )
    
            if filtro_barbeiro != "Todos":
                df_agenda = df_agenda[df_agenda["barbeiro"] == filtro_barbeiro]
    
            if df_agenda.empty:
                st.info(f"Nenhum horário marcado para {filtro_barbeiro}.")
            else:
                df_agenda = df_agenda.sort_values(by=["data", "horario"])
                # Converte a data de AAAA-MM-DD para DD/MM/AAAA
                df_agenda["data_br"] = pd.to_datetime(
                    df_agenda["data"]
                ).dt.strftime("%d/%m/%Y")

                # --- EXIBIÇÃO AGRUPADA POR DATA COM SEPARAÇÃO DISCRETA ---
                for data_dia, grupo in df_agenda.groupby("data_br", sort=False):
                    st.markdown(f"**📅 {data_dia}**")
                    st.dataframe(
                        grupo[["horario", "barbeiro", "cliente", "servico"]].rename(
                            columns={
                                "horario": "Horário",
                                "barbeiro": "Profissional",
                                "cliente": "Cliente",
                                "servico": "Serviço",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )
                    st.divider()

                st.write("**Gerenciar / Avisar Cliente**")

                opcoes = df_agenda.apply(
                    lambda r: (
                        f"{r['data_br']} às {r['horario']} - {r['cliente']} ({r['barbeiro']})"
                    ),
                    axis=1,
                ).tolist()

   
                st.divider()
                st.write("**Gerenciar / Avisar Cliente**")
    
                opcoes = df_agenda.apply(
                    lambda r: f"{r['data']} às {r['horario']} - {r['cliente']} ({r['barbeiro']})",
                    axis=1,
                ).tolist()

                indice_sel = st.selectbox(
                    "Selecione o agendamento",
                    range(len(opcoes)),
                    format_func=lambda i: opcoes[i],
                )
                dados_sel = df_agenda.iloc[indice_sel]
                id_sel = int(dados_sel["id"])

    
                tel_limpo = "".join(filter(str.isdigit, str(dados_sel["telefone"])))
                if not tel_limpo.startswith("55"):
                    tel_limpo = "55" + tel_limpo
    
                msg_lembrete = (
                    f"Olá {dados_sel['cliente']}! Passando para confirmar seu horário "
                    f"hoje às {dados_sel['horario']} com {dados_sel['barbeiro']}."
                )
                link_cliente = (
                    f"https://wa.me{tel_limpo}?text={urllib.parse.quote(msg_lembrete)}"
                )
    
                c_wa, c_del = st.columns(2)
                c_wa.link_button(
                    "💬 Chamar Cliente no WhatsApp",
                    link_cliente,
                    use_container_width=True,
                )
    
                if c_del.button(
                    "❌ Cancelar Horário", type="primary", use_container_width=True
                ):
                    cancelar_agendamento(id_sel)
                    st.success("Horário removido e liberado na agenda!")
                    st.rerun()

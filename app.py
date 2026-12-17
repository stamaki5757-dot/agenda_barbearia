from datetime import datetime
import urllib.parse
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st
from supabase import Client, create_client
import time
import re
from datetime import date
from native_date import native_date_input

# Diminue o espaço superior
st.markdown("""
    <style>
        .block-container {
            padding-top: 2.5rem;
            padding-bottom: 1rem;
        }
    </style>
""", unsafe_allow_html=True)


st.set_page_config(
    page_title="Agendamento", page_icon="✂️", layout="centered"
)

# --- CONFIGURAÇÕES ---
SENHA_PROFISSIONAL = "admin123"
WHATSAPP_ESTABELECIMENTO = "5511"  # DDI + DDD + Número (somente números)


# --- CONEXÃO COM SUPABASE ---
@st.cache_resource
def init_supabase() -> Client:
  url = st.secrets["SUPABASE_URL"]
  key = st.secrets["SUPABASE_KEY"]
  return create_client(url, key)


supabase = init_supabase()


def carregar_dados():
  resposta = (
      supabase.table("agendamentos").select("*").range(0, 9999).execute()
  )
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
          "profissional",
      ]
  )

def salvar_agendamento(data, horario, cliente, telefone, servico, profissional):
  dados = {
      "data": str(data),
      "horario": horario,
      "cliente": cliente,
      "telefone": telefone,
      "servico": servico,
      "profissional": profissional,
  }
  supabase.table("agendamentos").insert(dados).execute()


def cancelar_agendamento(id_agendamento):
  supabase.table("agendamentos").delete().eq("id", id_agendamento).execute()


# --- INTERFACE ------------------------------------------------------------------------------------------------------------------------------

st.markdown("#### ✂️ Agendamento ####")

# Verifica se "?admin=1" está na URL
modo_profissional = st.query_params.get("admin") == "1"

if not modo_profissional:

  # --- Cole a partir daqui no lugar do seu bloco de agendamento ---

  if "comprovante_wa" not in st.session_state:
    st.session_state.comprovante_wa = None

  # Limpa os campos de texto se o agendamento anterior deu certo
  if st.session_state.get("limpar_campos"):
    st.session_state.input_cliente = ""
    st.session_state.input_telefone = ""
    st.session_state.limpar_campos = False

#   profissional = st.selectbox("Escolha o Profissional", ["João", "Verônica"])
#   servico = st.selectbox(
#       "Serviço",
#       ["Corte (R$ 40)", "Barba (R$ 30)", "Corte + Barba (R$ 60)"],
#   )

    servicos_por_profissional = {
        "João": ["Corte", "Barba", "Corte + Barba"],
        "Verônica": ["Corte Feminino", "Escova", "Hidratação"],
        }

    profissional = st.selectbox(
        "Escolha o Profissional", list(servicos_por_profissional.keys())
        )
    servico = st.selectbox("Serviço", servicos_por_profissional[profissional])

  data = native_date_input(
      "Data", value=date.today(), min_value=date.today()
  )

  df_atual = carregar_dados()
  todos_horarios = [
      "09:00",
      "10:00",
      "11:00",
      "14:00",
      "15:00",
      "16:00",
      "17:00",
      "18:00",
  ]

  if not df_atual.empty:
    ocupados = df_atual[
        (df_atual["data"] == str(data)) & (df_atual["profissional"] == profissional)
    ]["horario"].tolist()
  else:
    ocupados = []

  horarios_livres = [h for h in todos_horarios if h not in ocupados]

  if not horarios_livres:
    st.warning("Sem horários disponíveis para este profissional nesta data.")
  else:
    with st.form("form_agendamento", clear_on_submit=False):
      horario = st.selectbox("Horários disponíveis", horarios_livres)
      cliente = st.text_input(
          "Seu Nome", placeholder="Ex: João Silva", key="input_cliente"
      )
      telefone = st.text_input(
          "Seu WhatsApp (com DDD)",
          placeholder="Ex: (11) 99999-8888",
          max_chars=15,
          key="input_telefone",
      )

      confirmar = st.form_submit_button("Confirmar Agendamento")

      if confirmar:
        tel_limpo = re.sub(r"\D", "", telefone)

        if data < date.today():
          st.error("Selecione uma data válida (a partir de hoje).")
        elif not cliente.strip():
          st.error("Por favor, preencha seu nome.")
        elif len(tel_limpo) != 11:
          st.error(
              "Digite um WhatsApp válido com DDD (11 números, ex: 11999998888)."
          )
        else:
            salvar_agendamento(data, horario, cliente.strip(), tel_limpo, servico, profissional)          
            data_formatada = data.strftime("%d/%m/%Y")
            st.success(f"Agendado para {data_formatada} às {horario}!")
            mensagem = (
                "Olá! Acabei de agendar um horário:\n"
                f"*Cliente:* {cliente}\n"
                f"*Profissional:* {profissional}\n"
                f"*Serviço:* {servico}\n"
                f"*Data:* {data_formatada} às {horario}"
            )
            
            link_wa = f"https://wa.me/{WHATSAPP_ESTABELECIMENTO}?text={urllib.parse.quote(mensagem)}"

            st.session_state.comprovante_wa = {
                "texto": f"Agendado para {data_formatada} às {horario}!",
                "link": link_wa,
            }
            st.session_state.limpar_campos = True
            st.rerun()
            
    st.html(
        """
        <style>
        [data-testid="stDateInput"] div[data-baseweb="input"] {
            position: relative !important;
            cursor: pointer !important;
        }
        /* Camada transparente que absorve o toque do dedo no Android sem acionar o input */
        .date-touch-shield {
            position: absolute;
            inset: 0;
            z-index: 10;
            background: transparent;
            cursor: pointer;
        }
        </style>

        <script>
        (function() {
            if (window._formAndroidFixApplied) return;
            window._formAndroidFixApplied = true;

            // Bloqueia qualquer tentativa programática do React/BaseWeb de focar no input de data
            const originalFocus = HTMLInputElement.prototype.focus;
            HTMLInputElement.prototype.focus = function(options) {
                if (this.closest && this.closest('[data-testid="stDateInput"]')) {
                    return; 
                }
                return originalFocus.apply(this, arguments);
            };

            function setNativeValue(element, value) {
                const lastValue = element.value;
                if (lastValue === value) return;
                const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                nativeSetter.call(element, value);
                const event = new Event('input', { bubbles: true });
                event.simulated = true;
                element.dispatchEvent(event);
            }

            function formatarTelefone(valor) {
                let v = valor.replace(/\\D/g, '').slice(0, 11);
                if (v.length > 7) return v.replace(/^(\\d{2})(\\d{5})(\\d{1,4}).*/, '($1) $2-$3');
                if (v.length > 2) return v.replace(/^(\\d{2})(\\d{1,5})/, '($1) $2');
                if (v.length > 0) return v.replace(/^(\\d{1,2})/, '($1');
                return v;
            }

            function aplicarControles() {
                // 1. Escudo de toque sobre o st.date_input (impede o Android de abrir teclado numérico)
                document.querySelectorAll('[data-testid="stDateInput"] div[data-baseweb="input"]').forEach(box => {
                    const inp = box.querySelector('input');
                    if (inp) {
                        inp.setAttribute('inputmode', 'none');
                        inp.setAttribute('readonly', 'readonly');
                        inp.setAttribute('tabindex', '-1');
                    }

                    if (!box.querySelector('.date-touch-shield')) {
                        const shield = document.createElement('div');
                        shield.className = 'date-touch-shield';
                        
                        shield.addEventListener('click', function(e) {
                            e.preventDefault();
                            e.stopPropagation();
                            
                            // Fecha o teclado caso estivesse aberto em outro campo (ex: WhatsApp)
                            if (document.activeElement && document.activeElement.blur) {
                                document.activeElement.blur();
                            }

                            // Abre o calendário clicando no container interno sem focar o input
                            if (inp) {
                                inp.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
                            }
                        });

                        box.appendChild(shield);
                    }
                });

                // 2. Navegação Enter no Nome
                const inputNome = document.querySelector('input[aria-label="Seu Nome"]');
                if (inputNome && !inputNome.dataset.enterNav) {
                    inputNome.dataset.enterNav = 'true';
                    inputNome.setAttribute('enterkeyhint', 'next');
                    inputNome.addEventListener('keydown', function(e) {
                        if (e.key === 'Enter' || e.keyCode === 13) {
                            e.preventDefault();
                            e.stopPropagation();
                            const w = document.querySelector('input[aria-label="Seu WhatsApp (com DDD)"]');
                            if (w) originalFocus.call(w);
                        }
                    }, true);
                }

                // 3. Máscara e navegação no WhatsApp
                const inputWhats = document.querySelector('input[aria-label="Seu WhatsApp (com DDD)"]');
                if (inputWhats && !inputWhats.dataset.masked) {
                    inputWhats.dataset.masked = 'true';
                    inputWhats.setAttribute('inputmode', 'tel');
                    inputWhats.setAttribute('enterkeyhint', 'done');

                    inputWhats.addEventListener('keydown', function(e) {
                        if (e.key === 'Enter' || e.keyCode === 13) {
                            e.preventDefault();
                            e.stopPropagation();
                            inputWhats.blur();
                            const form = inputWhats.closest('[data-testid="stForm"]');
                            if (form) {
                                const btn = form.querySelector('[data-testid="stFormSubmitButton"] button') || 
                                            Array.from(form.querySelectorAll('button')).find(b => b.textContent.includes('Confirmar'));
                                if (btn) btn.focus();
                            }
                        }
                    }, true);

                    inputWhats.addEventListener('beforeinput', function(e) {
                        if (e.inputType === 'deleteContentBackward') {
                            const val = e.target.value;
                            if (e.target.selectionStart === val.length && /\\D$/.test(val)) {
                                e.preventDefault();
                                const digits = val.replace(/\\D/g, '').slice(0, -1);
                                setNativeValue(e.target, formatarTelefone(digits));
                            }
                        }
                    });

                    inputWhats.addEventListener('input', function(e) {
                        if (e.simulated) return;
                        setNativeValue(e.target, formatarTelefone(e.target.value));
                    });
                }
            }

            aplicarControles();
            const obs = new MutationObserver(aplicarControles);
            obs.observe(document.body, { childList: true, subtree: true });
        })();
        </script>
        """,
        unsafe_allow_javascript=True,
    )

  # Exibe o sucesso, o botão do WhatsApp e o botão de novo agendamento na mesma linha
  comp = st.session_state.get("comprovante_wa")
  if comp is not None:
      col_msg, col_wa, col_novo = st.columns([2, 1.3, 1], vertical_alignment="center")
      
      with col_msg:
          st.success(comp["texto"])
          
      with col_wa:
          st.link_button(
              "📲 Enviar comprovante",
              comp["link"],
              use_container_width=True,
          )
          
      with col_novo:
          if st.button("🔄 Novo agendamento", use_container_width=True):
              st.session_state.comprovante_wa = None
              st.rerun()

else:
# === TELA EXCLUSIVA DO PROFISSIONAL (?admin=1) =================================================================================================

  if "logado" not in st.session_state:
    st.session_state.logado = False

  if not st.session_state.logado:
    senha_digitada = st.text_input("Senha de acesso", type="password")
    if st.button("Entrar"):
      if senha_digitada == SENHA_PROFISSIONAL:
        st.session_state.logado = True
        st.rerun()
      else:
        st.error("Senha incorreta.")
  else:

    df_completo = carregar_dados()

      # --- OCULTAR DATAS PASSADAS NA TELA (HORÁRIO DE BRASÍLIA) ---
    hoje_str = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%Y-%m-%d")
    df_agenda = df_completo.copy()
    if not df_agenda.empty:
      df_agenda = df_agenda[df_agenda["data"] >= hoje_str]

    if df_agenda.empty:
      st.info("Nenhum horário marcado de hoje em diante.")
    else:
      # --- FILTRO POR PROFISSIONAL ---
      filtro_profissional = st.selectbox(
          "Selecione o Profissional:",
          [" ", "João", "Verônica"],
          key="filtro_profissional_admin",
      )

      if filtro_profissional != "":
        df_agenda = df_agenda[df_agenda["profissional"] == filtro_profissional]

      if df_agenda.empty:
        st.info(f"Nenhum horário marcado para {filtro_profissional}.")
      else:
        df_agenda = df_agenda.sort_values(by=["data", "horario"])

        # Converte a data de AAAA-MM-DD para DD/MM/AAAA
        df_agenda["data_br"] = pd.to_datetime(df_agenda["data"]).dt.strftime(
            "%d/%m/%Y"
        )

    #=============================================================================================================================
        st.markdown('')
        #st.write("***Gerenciar / Avisar Cliente***")
        opcoes = df_agenda.apply(
            lambda r: (
                f"{r['data_br']} às {r['horario']} - {r['cliente']}"
            ),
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
            f"no dia {dados_sel['data_br']} às {dados_sel['horario']} com {dados_sel['profissional']}."
        )
        link_cliente = f"https://wa.me/{tel_limpo}?text={urllib.parse.quote(msg_lembrete)}"

        c_wa, c_del = st.columns(2)
        c_wa.link_button(
            "💬 Chamar Cliente no WhatsApp",
            link_cliente,
            width='stretch',
        )

        if c_del.button(
            "❌ Cancelar Horário", type="primary", width='stretch'
        ):
          cancelar_agendamento(id_sel)
          st.success("Agendamento cancelado!")
          time.sleep(2.5)  # Pausa por 2.5 segundos para você ler a mensagem
          st.rerun()
        st.markdown('')

    #=============================================================================================================================
        # --- EXIBIÇÃO AGRUPADA POR DATA COM SEPARAÇÃO DISCRETA ---
        for data_dia, grupo in df_agenda.groupby("data_br", sort=False):
          st.markdown(f"***📅 {data_dia}***")
          st.dataframe(
              grupo[["horario",  "cliente", "servico"]].rename(
                  columns={
                      "horario": "Horário",
                      #"profissional": "Profissional",
                      "cliente": "Cliente",
                      "servico": "Serviço",
                  }
              ),
              width='stretch',
              hide_index=True,
          )
    #=============================================================================================================================
    st.divider()    
    # --- BOTÃO DE BACKUP COMPLETO EM CSV (ANTES DOS FILTROS) ---
    if not df_completo.empty:
      df_export = df_completo.sort_values(by=["data", "horario"])
      csv_bytes = df_export.to_csv(index=False, sep=";").encode("utf-8-sig")
      nome_arquivo = f"backup_agendamentos_{datetime.now(ZoneInfo('America/Sao_Paulo')).strftime('%Y%m%d_%H%M')}.csv"

      st.download_button(
          label="📥 Baixar Backup Completo (CSV)",
          data=csv_bytes,
          file_name=nome_arquivo,
          mime="text/csv",
          width='stretch',
      )

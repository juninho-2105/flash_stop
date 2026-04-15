import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import datetime

# ==================== CONFIGURAÇÃO & SEGURANÇA ====================
st.set_page_config(page_title="Flash Stop - Gestão por PDV", layout="wide", page_icon="⚡")

# Conexão com Google Sheets (Necessário configurar link nos Secrets)
conn = st.connection("gsheets", type=GSheetsConnection)

def carregar_aba(nome_aba):
    try:
        return conn.read(worksheet=nome_aba)
    except:
        return pd.DataFrame()

# --- LOGIN ---
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False

if not st.session_state.autenticado:
    st.title("⚡ Acesso Flash Stop")
    with st.form("login"):
        u = st.text_input("Usuário")
        s = st.text_input("Senha", type="password")
        if st.form_submit_button("Entrar"):
            if u == "admin" and s == "flash123":
                st.session_state.autenticado = True
                st.rerun()
            else:
                st.error("Credenciais inválidas")
    st.stop()

# ==================== MENU LATERAL ====================
st.sidebar.image("https://i.imgur.com/8Qj8jN4.png", width=150) # Link da sua logo
menu = st.sidebar.radio("⚡ Navegação", 
    ["🛍️ Realizar Venda", "📋 Relatório por PDV", "📍 Cadastrar Pontos", "📟 Máquinas (Automação)"])

# ==================== 1. CADASTRAR PONTOS ====================
if menu == "📍 Cadastrar Pontos":
    st.header("📍 Gestão de Unidades (PDVs)")
    with st.form("novo_ponto"):
        nome = st.text_input("Nome da Unidade (ex: Loja Centro, Unidade Posto)")
        obs = st.text_input("Observações")
        if st.form_submit_button("Salvar Novo Ponto"):
            novo_p = pd.DataFrame([{"nome": nome, "obs": obs}])
            pontos_at = pd.concat([carregar_aba("pontos"), novo_p], ignore_index=True)
            conn.update(worksheet="pontos", data=pontos_at)
            st.success(f"Unidade {nome} cadastrada!")

    st.subheader("Unidades Ativas")
    st.dataframe(carregar_aba("pontos"), use_container_width=True)

# ==================== 2. REALIZAR VENDA (COM SEPARAÇÃO) ====================
elif menu == "🛍️ Realizar Venda":
    st.header("🛍️ Nova Venda")
    pontos_df = carregar_aba("pontos")
    
    if pontos_df.empty:
        st.warning("⚠️ Primeiro, cadastre um Ponto de Venda no menu ao lado.")
    else:
        with st.form("venda"):
            # O ponto de venda é o primeiro campo obrigatório
            ponto_venda = st.selectbox("📍 Selecione o PDV", pontos_df['nome'].tolist())
            
            col1, col2 = st.columns(2)
            produto = col1.text_input("Produto / Descrição")
            valor = col2.number_input("Valor Total R$", min_value=0.0)
            forma = st.selectbox("Forma de Pagamento", ["Dinheiro", "Pix", "Cartão Débito", "Cartão Crédito"])
            
            if st.form_submit_button("Finalizar Venda"):
                venda_df = pd.DataFrame([{
                    "data": datetime.now().strftime("%d/%m/%Y %H:%M"),
                    "pdv": ponto_venda, # Coluna de separação
                    "produto": produto,
                    "valor": valor,
                    "forma": forma
                }])
                vendas_at = pd.concat([carregar_aba("vendas"), venda_df], ignore_index=True)
                conn.update(worksheet="vendas", data=vendas_at)
                st.success(f"Venda registrada para {ponto_venda}!")
                st.balloons()

# ==================== 3. RELATÓRIO CONTÁBIL SEPARADO ====================
elif menu == "📋 Relatório por PDV":
    st.header("📋 Contabilidade Segmentada")
    vendas = carregar_aba("vendas")
    
    if vendas.empty:
        st.info("Nenhuma venda registrada até o momento.")
    else:
        # Filtro seletor de PDV
        lista_pdvs = ["TODOS"] + vendas['pdv'].unique().tolist()
        escolha = st.selectbox("Filtrar Relatório por Unidade:", lista_pdvs)
        
        if escolha == "TODOS":
            df_filtrado = vendas
        else:
            df_filtrado = vendas[vendas['pdv'] == escolha]
        
        # Métricas Dinâmicas
        c1, c2, c3 = st.columns(3)
        c1.metric(f"Total {escolha}", f"R$ {df_filtrado['valor'].sum():.2f}")
        c2.metric("Nº de Vendas", len(df_filtrado))
        c3.metric("Ticket Médio", f"R$ {df_filtrado['valor'].mean():.2f}" if len(df_filtrado)>0 else "R$ 0")
        
        st.subheader(f"Datalhamento de Vendas - {escolha}")
        st.dataframe(df_filtrado, use_container_width=True)
        
        # Exportação
        st.download_button("📥 Baixar Relatório (CSV)", df_filtrado.to_csv(index=False), f"relatorio_{escolha}.csv")
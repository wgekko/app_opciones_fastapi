import streamlit as st
import pandas as pd
import numpy as np
import base64
import requests
from pathlib import Path
import streamlit.components.v1 as components
import plotly.graph_objects as go
import warnings
warnings.filterwarnings("ignore")

# Modulos rápidos que mantenemos en Streamlit para renderizado de tablas/gráficos
from data.yfinance_provider import YFinanceProvider
from pricing.black_scholes import BlackScholesModel
from components.charts import plot_volatility_surface_3d, plot_payoff_profile
from components.tables import render_greeks_table
from strategies.builder import get_strategy_presets
from strategies.payoff import calculate_strategy_payoff
from ml_models.anomaly_detector import detect_price_anomalies

# URL DE TU MOTOR DE CÁLCULO
API_URL = "http://localhost:8000"

# --- 1. CONFIGURACIÓN Y SIDEBAR GLOBAL ---
st.set_page_config(page_title="Quant Options Analytics", layout="wide", page_icon=":material/analytics:")

st.sidebar.subheader(":material/terminal: Terminal Cuantitativa")
modulo = st.sidebar.radio("Módulos", [
    "Dashboard General", 
    "Option Chain Analyzer",
    "Greeks & Pricing",
    "Estrategias Multi-Leg",
    "Machine Learning Predictivo",
    "Quantum Finance"
], index=0)

ticker_input = st.sidebar.text_input("Ticker del Activo", value="SPY").upper()
risk_free = st.sidebar.number_input("Risk Free Rate (%)", value=5.0) / 100

# CSS global
st.markdown("""
    <style>
    .stAlert > div { text-align: center; display: flex; justify-content: center; }
    </style>
""", unsafe_allow_html=True)

# --- CARGA DE ANIMACIONES ---
def get_html_data_url(file_path):
    try:
        content = Path(file_path).read_text(encoding="utf-8")
        b64 = base64.b64encode(content.encode()).decode()
        return f"data:text/html;base64,{b64}"
    except:
        return ""

opcion1_html = get_html_data_url("static/index2.html")
opcion2_html = get_html_data_url("static/texto-2.html")

# Carga de Datos de Mercado
@st.cache_data(ttl=300)
def load_market_data(ticker: str):
    provider = YFinanceProvider(ticker)
    spot = provider.get_spot_price()
    chain = provider.get_option_chain()
    return spot, chain

# --- 2. LAYOUT PRINCIPAL ---
col_izq, col_central, col_der = st.columns([1, 10, 1])

with col_central:    
    st.subheader(":material/terminal: Terminal Quant Avanzada Opciones/Futuros", anchor=False, text_alignment="center")
    
    v1, v2 = st.columns(2)
    with v1:        
        if opcion1_html: st.iframe(opcion1_html, height=320)
    with v2:
        if opcion2_html: st.iframe(opcion2_html, height=320)
        
    st.markdown("---")

    # CARGA DATOS BASE
    try:
        with st.spinner(f"Cargando datos para {ticker_input}..."):
            spot_price, df_options = load_market_data(ticker_input)
            
        # --- MÓDULO 1: DASHBOARD ---
        if modulo == "Dashboard General":
            st.subheader(f"Dashboard General: {ticker_input}")
            if df_options.empty: 
                st.warning("No hay datos disponibles para desplegar el Dashboard.")
            else:
                avg_iv_decimal = df_options['impliedVolatility'].mean()
                avg_iv_pct = avg_iv_decimal * 100
                provider = YFinanceProvider(ticker_input)
                vol_stats = provider.calculate_volatility_stats(avg_iv_decimal)
                pcr_ratio = provider.calculate_put_call_ratio(df_options)
                
                col1, col2, col3 = st.columns(3)
                col1.metric("Precio Spot Actual", f"${spot_price:.2f}")
                col2.metric("Volatilidad Implícita (IV) Promedio", f"{avg_iv_pct:.2f}%")
                col3.metric("Opciones Activas en Cadena", f"{len(df_options):,}")
                
                st.divider()
                st.subheader("Estadísticas de Volatilidad Avanzada & Sentimiento")
                g1, g2, g3 = st.columns(3)
                g1.metric("IV Rank (1 Año)", f"{vol_stats['rank']:.1f}%")
                g2.metric("IV Percentile (1 Año)", f"{vol_stats['percentile']:.1f}%")
                
                sentiment_text = "Sentimiento: BAJISTA" if pcr_ratio > 1.0 else "Sentimiento: ALCISTA"
                sentiment_color = "inverse" if pcr_ratio > 1.0 else "normal"
                g3.metric("Put-Call Ratio (Volumen)", f"{pcr_ratio:.2f}", delta=sentiment_text, delta_color=sentiment_color)
                
                fig = go.Figure(data=[go.Histogram(x=df_options['impliedVolatility']*100, nbinsx=50, marker_color='#38bdf8')])
                fig.update_layout(xaxis_title="IV (%)", yaxis_title="Frecuencia", template="plotly_dark", margin=dict(l=10, r=10, t=30, b=10))
                st.plotly_chart(fig, width='stretch')
                
        # --- MÓDULO 2: OPTION CHAIN ---
        elif modulo == "Option Chain Analyzer":
            st.subheader(f"Option Chain & Greeks Analyzer: {ticker_input}")
            if df_options.empty:
                st.warning("No hay datos de opciones disponibles.")
            else:
                col_f1, col_f2 = st.columns(2)
                fechas = sorted(df_options['expiration_date'].dt.strftime('%Y-%m-%d').unique())
                selected_date = col_f1.selectbox("Fecha de Expiración", fechas)
                option_type = col_f2.selectbox("Tipo de Opción", ["CALL", "PUT"])
                
                df_filtered = df_options[(df_options['expiration_date'].dt.strftime('%Y-%m-%d') == selected_date) & 
                                        (df_options['option_type'] == option_type.lower())].copy()
                
                greeks_data = []
                for _, row in df_filtered.iterrows():
                    bsm = BlackScholesModel(S=spot_price, K=row['strike'], T=row['dte'], r=risk_free, sigma=row['impliedVolatility'])
                    greeks = bsm.greeks(option_type=option_type.lower())
                    greeks['Theoretical Price'] = bsm.price(option_type=option_type.lower())
                    greeks['Strike'] = row['strike']
                    greeks['IV'] = row['impliedVolatility']
                    greeks_data.append(greeks)
                    
                df_display = pd.merge(df_filtered[['strike', 'lastPrice', 'volume', 'openInterest']], pd.DataFrame(greeks_data), left_on='strike', right_on='Strike')
                
                st.info("Tabla de datos básico")
                st.dataframe(df_display.set_index('strike').style.background_gradient(cmap='viridis', subset=['Delta', 'Gamma', 'Vega', 'Vanna', 'Volga']))
                st.info("Tabla de datos destacados")
                render_greeks_table(df_display)
                
                fig_surface = plot_volatility_surface_3d(df_options, spot_price)
                st.plotly_chart(fig_surface, width='stretch') 

        # --- MÓDULO 3: CALCULADORA GRIEGAS ---
        elif modulo == "Greeks & Pricing":
            st.subheader(f"Calculadora Avanzada de Griegas: {ticker_input}")
            col_p1, col_p2 = st.columns([1, 2])
            with col_p1:
                opt_type = st.selectbox("Tipo de Contrato", ["Call", "Put"])
                strike_p = st.number_input("Precio de Ejercicio (K)", value=round(spot_price, 2))
                dte_p = st.number_input("Días al Vencimiento (DTE)", value=30.0) / 365.25
                div_yield = st.number_input("Dividend Yield (q %)", value=0.0) / 100
                default_vol = df_options['impliedVolatility'].mean() if not df_options.empty else 0.20
                vol_p = st.slider("Volatilidad Implícita (IV %)", min_value=5, max_value=150, value=int(default_vol*100)) / 100
                
            with col_p2:
                bs_model = BlackScholesModel(S=spot_price, K=strike_p, T=dte_p, r=risk_free, sigma=vol_p, q=div_yield)
                bs_price = bs_model.price(opt_type.lower())
                bs_greeks = bs_model.greeks(opt_type.lower())
                
                st.metric(label=f"Precio Teórico de la {opt_type}", value=f"${bs_price:.4f}")
                g1, g2, g3, g4, g5, g6, g7 = st.columns(7)
                g1.metric("Delta", f"{bs_greeks['Delta']:.3f}")
                g2.metric("Gamma", f"{bs_greeks['Gamma']:.4f}")
                g3.metric("Vega", f"{bs_greeks['Vega']:.3f}")
                g4.metric("Theta", f"{bs_greeks['Theta']:.3f}")
                g5.metric("Rho", f"{bs_greeks['Rho']:.3f}")
                g6.metric("Vanna", f"{bs_greeks['Vanna']:.4f}")
                g7.metric("Volga", f"{bs_greeks['Volga']:.4f}")

        # --- MÓDULO 4: MULTI-LEG ---
        elif modulo == "Estrategias Multi-Leg":
            st.subheader("Constructor de Estrategias Combinadas (Multi-Leg)")
            presets = get_strategy_presets(spot_price)
            selected_preset = st.selectbox("Seleccionar Plantilla", list(presets.keys()))
            edited_legs = st.data_editor(presets[selected_preset], num_rows="dynamic", width='stretch')
            
            if edited_legs:
                s_t = np.linspace(spot_price * 0.6, spot_price * 1.4, 200)
                try:
                    total_pnl = calculate_strategy_payoff(s_t, edited_legs)
                    max_profit = np.max(total_pnl)
                    max_loss = np.min(total_pnl)
                    
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Máxima Ganancia", f"${max_profit:.2f}" if max_profit < 999999 else "Ilimitada")
                    c2.metric("Máximo Riesgo", f"${abs(max_loss):.2f}" if max_loss > -999999 else "Ilimitado")
                    net_premium = sum((leg['premium'] if leg['action'] == 'buy' else -leg['premium']) * leg.get('qty', 1) for leg in edited_legs)
                    c3.metric("Débito Neto" if net_premium >= 0 else "Crédito Neto", f"${abs(net_premium * 100):.2f}")
                    
                    fig_payoff = plot_payoff_profile(s_t, total_pnl, spot_price)
                    st.plotly_chart(fig_payoff, width='stretch')
                except:
                    st.info("Rellena todos los campos de la tabla.")

        # --- MÓDULO 5: MACHINE LEARNING (API) ---
        elif modulo == "Machine Learning Predictivo":
            st.subheader(f"AI Intelligence Center: {ticker_input}")
            tab1, tab2, tab3 = st.tabs(["Clasificación", "Regresión", "Arbitraje"])
            
            with tab1:
                st.markdown("Consultando Motor Predictivo (API)...")
                try:
                    resp = requests.get(f"{API_URL}/api/ml/classification", params={"ticker": ticker_input})
                    if resp.status_code == 200:
                        data = resp.json()
                        col_m1, col_m2 = st.columns(2)
                        signal = "ALCISTA" if data['pred_class'] == 1 else "BAJISTA / LATERAL"
                        col_m1.metric("Dirección Proyectada", signal, delta=f"Probabilidad: {data['prob_up']*100:.1f}%")
                        col_m2.metric("Precisión (Accuracy)", f"{data['metrics']['Accuracy']*100:.1f}%")
                        
                        df_imp = pd.DataFrame(list(data['importances'].items()), columns=['Variable', 'Importancia']).sort_values(by='Importancia')
                        fig_imp = go.Figure(go.Bar(x=df_imp['Importancia'], y=df_imp['Variable'], orientation='h'))
                        fig_imp.update_layout(template="plotly_dark", height=300)
                        st.plotly_chart(fig_imp, width='stretch')
                    else:
                        st.error("Error en el servidor de ML")
                except:
                    st.error("No se pudo conectar con el Backend (FastAPI)")

            with tab2:
                try:
                    resp = requests.get(f"{API_URL}/api/ml/regression", params={"ticker": ticker_input})
                    if resp.status_code == 200:
                        data = resp.json()
                        r1, r2, r3 = st.columns(3)
                        r1.metric("Volatilidad Proyectada", f"{data['predicted_val']*100:.2f}%")
                        r2.metric("Error (MAE)", f"{data['metrics']['MAE']*100:.2f}%")
                        r3.metric("R² Score", f"{data['metrics']['R2']:.2f}")
                except:
                    pass

            with tab3:
                st.markdown("Escáner de Arbitraje")
                if not df_options.empty:
                    fechas_anom = sorted(df_options['expiration_date'].dt.strftime('%Y-%m-%d').unique())
                    selected_date_anom = st.selectbox("Expiración", fechas_anom)
                    df_slice = df_options[df_options['expiration_date'].dt.strftime('%Y-%m-%d') == selected_date_anom].copy()
                    
                    greeks_data = []
                    for _, row in df_slice.iterrows():
                        bsm = BlackScholesModel(S=spot_price, K=row['strike'], T=row['dte'], r=risk_free, sigma=row['impliedVolatility'])
                        greeks_data.append({'Strike': row['strike'], 'Tipo': row['option_type'].upper(), 'lastPrice': row['lastPrice'], 'Theoretical Price': bsm.price(option_type=row['option_type'])})
                    
                    z_thresh = st.slider("Z-Score Umbral", 1.0, 3.0, 1.5)
                    df_anomalies = detect_price_anomalies(pd.DataFrame(greeks_data), z_threshold=z_thresh)
                    anomalies_found = df_anomalies[df_anomalies['Alerta_Sujeta'] != 'Normal']
                    st.metric("Oportunidades", len(anomalies_found))
                    if not anomalies_found.empty: st.dataframe(anomalies_found, width='stretch')

        # --- MÓDULO 6: QUANTUM (API) ---
        elif modulo == "Quantum Finance":
            st.subheader(f"Laboratorio Cuántico: {ticker_input}")
            col1, col2 = st.columns([1, 2])
            
            with col1:
                qubits = st.slider("Qubits", 2, 8, 5)
                strike_q = st.number_input("Strike Price (K)", value=round(spot_price, 2))
                dte_q = st.number_input("DTE", value=30.0) / 365.25
                vol_q = st.number_input("IV", value=float(df_options['impliedVolatility'].mean() if not df_options.empty else 0.20))
                run_qmc = st.button("Ejecutar Quantum Monte Carlo", type="primary", width='stretch')          

            with col2:
                if run_qmc:
                    with st.spinner("Consultando Motor Cuántico (Qiskit API)..."):
                        try:
                            resp = requests.get(f"{API_URL}/api/pricing/quantum", params={
                                "s": spot_price, "k": strike_q, "t": dte_q, "r": risk_free, "sigma": vol_q, "qubits": qubits
                            })
                            if resp.status_code == 200:
                                res = resp.json()
                                st.success("¡Simulación Cuántica Completada en el Backend!")
                                
                                met1, met2, met3 = st.columns(3)
                                met1.metric("Precio Call Cuántico", f"${res['quantum_price']:.4f}")
                                met2.metric("Qubits Activos", res['qubits_used'])
                                met3.metric("Estados (2^n)", res['quantum_states'])
                                
                                st.divider()
                                b1, b2, b3 = st.columns(3)
                                b1.metric("Monte Carlo Clásico", f"${res['classic_mc']:.4f}")
                                b2.metric("Binomial Europea", f"${res['binomial_euro']:.4f}")
                                b3.metric("Binomial Americana", f"${res['binomial_amer']:.4f}")
                                
                                fig_q = go.Figure(go.Bar(x=np.round(res['s_t'], 2), y=res['probs'], marker_color='#a3e635'))
                                fig_q.add_vline(x=strike_q, line_dash="dash", line_color="#ef4444", annotation_text="Strike")
                                fig_q.add_vline(x=spot_price, line_dash="solid", line_color="#f8fafc", annotation_text="Spot Actual")
                            

                                fig_q.update_layout(title="Distribución Cuántica", template="plotly_dark")
                                st.plotly_chart(fig_q, width='stretch')
                                
                            else:
                                st.error("Error ejecutando Qiskit en el servidor")
                        except Exception as e:
                            st.error(f"Error de red: {e}")

    except Exception as e:
        st.error(f"Error general: {e}")
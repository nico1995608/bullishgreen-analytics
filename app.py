import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from src.data_fetcher import get_stock_data, detect_volume_anomalies, get_fundamental_data, get_smart_news, get_seasonality_matrix

# --- 1. CONFIGURACIÓN Y ESTILOS PREMIUM ---
st.set_page_config(page_title="BullishGreen | Institutional", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; background-color: #FAFAFA; }
    h1 { color: #1B5E20 !important; font-weight: 800; letter-spacing: -1px; }
    h2, h3 { color: #2E7D32 !important; font-weight: 600; }
    div[data-testid="metric-container"] {
        background: #FFFFFF; border: 1px solid #E0E0E0; padding: 20px; border-radius: 12px; box-shadow: 0px 4px 6px rgba(0, 0, 0, 0.02); transition: transform 0.2s ease-in-out;
    }
    div[data-testid="metric-container"]:hover { transform: translateY(-3px); box-shadow: 0px 8px 15px rgba(46, 125, 50, 0.1); }
    .stButton>button {
        background: linear-gradient(135deg, #2E7D32 0%, #1B5E20 100%); color: white; font-weight: 600; border-radius: 8px; border: none; width: 100%; padding: 10px; box-shadow: 0px 4px 10px rgba(46, 125, 50, 0.3);
    }
    .stButton>button:hover { background: linear-gradient(135deg, #1B5E20 0%, #003300 100%); }
    .stTabs [data-baseweb="tab-list"] { gap: 24px; }
    .stTabs [data-baseweb="tab"] { height: 50px; white-space: pre-wrap; background-color: transparent; border-radius: 4px 4px 0px 0px; gap: 1px; padding-top: 10px; padding-bottom: 10px; }
    .stTabs [aria-selected="true"] { color: #2E7D32 !important; font-weight: 600; border-bottom: 3px solid #2E7D32; }
    </style>
    """, unsafe_allow_html=True)

# --- 2. HEADER ---
col_logo, col_title = st.columns([1, 11])
with col_logo:
    st.image("https://cdn-icons-png.flaticon.com/512/2150/2150410.png", width=60)
with col_title:
    st.title("BullishGreen Analytics Terminal")
    st.markdown("Plataforma de Inteligencia Cuantitativa y Fundamental")

# --- 3. SIDEBAR (CONTROL PANEL) ---
TICKERS_SUGERIDOS = {"FSLR": "First Solar", "ENPH": "Enphase Energy", "AAPL": "Apple", "TSLA": "Tesla", "NVDA": "Nvidia", "MELI": "Mercado Libre", "GGAL": "Grupo Galicia", "SPY": "S&P 500 ETF"}

st.sidebar.header("⚙️ Configuración del Modelo")
opcion_ticker = st.sidebar.selectbox("Seleccionar Target", list(TICKERS_SUGERIDOS.keys()) + ["Búsqueda Manual"], format_func=lambda x: f"{x} - {TICKERS_SUGERIDOS[x]}" if x in TICKERS_SUGERIDOS else x)
ticker = st.sidebar.text_input("Ingresar Ticker", value="") if opcion_ticker == "Búsqueda Manual" else opcion_ticker
periodo = st.sidebar.select_slider("Ventana de Tiempo", options=["3mo", "6mo", "1y", "2y", "5y", "max"], value="1y")

st.sidebar.markdown("---")
st.sidebar.subheader("Overlays del Gráfico")
mostrar_sma = st.sidebar.checkbox("Medias Móviles (SMA 50/200)", value=True)
benchmark = st.sidebar.checkbox("Benchmark SPY (Base 100)")

st.sidebar.markdown("---")
st.sidebar.caption("Desarrollado por Nicolás Roset | Portfolio M&A y Datos")

# --- 4. MOTOR PRINCIPAL ---
if st.sidebar.button("🚀 Ejecutar Análisis", disabled=(opcion_ticker == "Búsqueda Manual" and ticker == "")):
    with st.spinner(f"Extrayendo y procesando data de {ticker}..."):
        df = get_stock_data(ticker, period=periodo)
        fundamentals = get_fundamental_data(ticker)
        
        if df is not None and not df.empty and fundamentals:
            st.success(f"Target Fijado: {fundamentals['Nombre']} ({ticker}) | Sector: {fundamentals['Sector']}")
            
            tab_resumen, tab_tech, tab_quant, tab_nlp = st.tabs(["📊 Resumen Ejecutivo", "📈 Technicals & Pricing", "🧠 Quant & Estacionalidad", "📰 NLP News Sentiment"])
            
            # --- TAB 1: RESUMEN M&A ---
            with tab_resumen:
                st.markdown("### Métricas de Valuación y Rentabilidad")
                c1, c2, c3, c4 = st.columns(4)
                
                # Conversión de Market Cap a Millones (M)
                market_cap_millions = fundamentals['Market Cap'] / 1_000_000
                c1.metric("Market Cap", f"${market_cap_millions:,.0f} M")
                
                c2.metric("P/E Ratio", fundamentals['P/E Ratio'])
                c3.metric("Margen EBITDA", fundamentals['Margen EBITDA'])
                c4.metric("Beta (Volatilidad)", fundamentals['Beta'])
                
                # MÓDULO: Consenso de Analistas
                st.markdown("---")
                st.markdown("### 🎯 Consenso de Wall Street & Potencial de Upside")
                
                if fundamentals.get('Target Mean') and fundamentals.get('Current Price'):
                    st.markdown(f"Basado en las estimaciones a 12 meses de **{fundamentals['Analistas']} bancos de inversión/analistas**. Recomendación de consenso: **{fundamentals['Recomendacion']}**.")
                    
                    min_val = min(fundamentals['Target Low'], fundamentals['Current Price']) * 0.9 if fundamentals['Target Low'] else fundamentals['Current Price'] * 0.9
                    max_val = max(fundamentals['Target High'], fundamentals['Current Price']) * 1.1 if fundamentals['Target High'] else fundamentals['Current Price'] * 1.2
                    
                    fig_target = go.Figure(go.Indicator(
                        mode = "number+gauge+delta",
                        value = fundamentals['Current Price'],
                        delta = {'reference': fundamentals['Target Mean'], 'position': "top", 'valueformat': "$.2f", 'suffix': " vs Target Medio"},
                        domain = {'x': [0.1, 1], 'y': [0.2, 0.9]},
                        title = {'text': "Precio<br>Actual"},
                        gauge = {
                            'shape': "bullet",
                            'axis': {'range': [min_val, max_val]},
                            'threshold': {
                                'line': {'color': "#D32F2F", 'width': 3},
                                'thickness': 0.75,
                                'value': fundamentals['Target Mean']
                            },
                            'steps': [
                                {'range': [min_val, fundamentals['Target Low'] if fundamentals['Target Low'] else min_val], 'color': "#E0E0E0"},
                                {'range': [fundamentals['Target Low'] if fundamentals['Target Low'] else min_val, fundamentals['Target High'] if fundamentals['Target High'] else max_val], 'color': "#F5F5F5"}
                            ],
                            'bar': {'color': "#2E7D32"}
                        }
                    ))
                    fig_target.update_layout(height=200, margin=dict(t=30, b=20, l=0, r=0), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                    
                    st.plotly_chart(fig_target, use_container_width=True)
                    st.caption("🟢 Barra Verde: Precio Actual | 🔴 Línea Roja: Target Promedio (Mean) | ⬛ Zonas grises: Rango entre estimación más baja y más alta.")
                else:
                    st.info("No hay suficientes estimaciones de analistas de Wall Street disponibles para modelar el upside de este activo.")

            # --- TAB 2: TECHNICALS & PRICING ---
            with tab_tech:
                fig = go.Figure()
                if benchmark:
                    spy_df = get_stock_data("SPY", period=periodo)
                    if spy_df is not None:
                        df['Normalized'] = (df['Close'] / df['Close'].iloc[0]) * 100
                        spy_df['Normalized'] = (spy_df['Close'] / spy_df['Close'].iloc[0]) * 100
                        fig.add_trace(go.Scatter(x=df['Date'], y=df['Normalized'], name=ticker, line=dict(color='#2E7D32', width=3)))
                        fig.add_trace(go.Scatter(x=spy_df['Date'], y=spy_df['Normalized'], name='S&P 500', line=dict(color='#9E9E9E', width=2, dash='dot')))
                        fig.update_layout(yaxis_title="Retorno Relativo (Base 100)")
                else:
                    fig.add_trace(go.Scatter(x=df['Date'], y=df['Close'], name='Precio', line=dict(color='#2E7D32', width=2.5), fill='tozeroy', fillcolor='rgba(46, 125, 50, 0.1)'))
                    fig.update_layout(yaxis_title="Precio USD")
                
                if mostrar_sma and not benchmark:
                    df['SMA_50'] = df['Close'].rolling(window=50).mean()
                    df['SMA_200'] = df['Close'].rolling(window=200).mean()
                    fig.add_trace(go.Scatter(x=df['Date'], y=df['SMA_50'], name='SMA 50', line=dict(color='#FFA000', width=1.5)))
                    fig.add_trace(go.Scatter(x=df['Date'], y=df['SMA_200'], name='SMA 200', line=dict(color='#D32F2F', width=1.5)))

                fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', height=450, hovermode="x unified", margin=dict(l=0, r=0, t=10, b=0))
                st.plotly_chart(fig, use_container_width=True)
                
                st.markdown("#### 🚨 Radar de Anomalías de Volumen")
                anomalies_df = detect_volume_anomalies(df)
                if not anomalies_df.empty:
                    st.dataframe(anomalies_df[['Date', 'Close', 'Volume']].style.format({'Close': '${:.2f}', 'Volume': '{:,.0f}'}), use_container_width=True)
                else:
                    st.info("Sin anomalías de volumen recientes.")

            # --- TAB 3: QUANT & ESTACIONALIDAD ---
            with tab_quant:
                col_q1, col_q2 = st.columns([2, 1])
                with col_q1:
                    st.markdown("### 📅 Mapa de Calor: Retornos Mensuales (%)")
                    st.markdown("Identifica estacionalidad y patrones históricos de comportamiento del activo.")
                    seasonality = get_seasonality_matrix(df)
                    if seasonality is not None:
                        fig_heat = px.imshow(seasonality, text_auto=".1f", aspect="auto", color_continuous_scale="RdYlGn", origin='lower')
                        fig_heat.update_layout(height=350, margin=dict(l=0, r=0, t=10, b=0))
                        st.plotly_chart(fig_heat, use_container_width=True)
                
                with col_q2:
                    st.markdown("### 📉 Drawdown (Riesgo)")
                    fig_dd = go.Figure()
                    fig_dd.add_trace(go.Scatter(x=df['Date'], y=df['Drawdown'] * 100, fill='tozeroy', line=dict(color='#D32F2F', width=1)))
                    fig_dd.update_layout(plot_bgcolor='white', height=350, yaxis_title="Caída desde Máximo (%)", margin=dict(l=0, r=0, t=10, b=0))
                    st.plotly_chart(fig_dd, use_container_width=True)

            # --- TAB 4: NLP NEWS SENTIMENT ---
            with tab_nlp:
                st.markdown("### 🤖 Procesamiento Léxico de Noticias (RSS)")
                st.markdown("El motor analiza los titulares en tiempo real buscando *keywords* financieras para estimar el sentimiento del mercado.")
                
                noticias = get_smart_news(ticker)
                if noticias:
                    for n in noticias:
                        st.markdown(f"""
                        <div style="background-color: {n['color']}; padding: 15px; border-radius: 8px; margin-bottom: 10px; border-left: 5px solid {'#2E7D32' if 'Alcista' in n['sentimiento'] else '#D32F2F' if 'Bajista' in n['sentimiento'] else '#9E9E9E'};">
                            <h5 style="margin: 0; color: #333;">{n['titulo']}</h5>
                            <div style="display: flex; justify-content: space-between; margin-top: 5px;">
                                <small style="font-weight: bold;">{n['sentimiento']}</small>
                                <a href="{n['link']}" target="_blank" style="text-decoration: none; color: #1976D2; font-size: 14px;">Leer fuente original ↗</a>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.warning("No se pudo procesar el feed de noticias en este momento.")

            # --- EXPORTACIÓN AL FINAL ---
            st.markdown("---")
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Exportar Modelo de Datos Completo (CSV)", data=csv, file_name=f"{ticker}_Quant_Data.csv", mime='text/csv')

        else:
            st.error("Error al procesar el activo. Intenta con otro Ticker.")
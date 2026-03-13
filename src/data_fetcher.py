import yfinance as yf
import pandas as pd
import numpy as np
import urllib.request
import xml.etree.ElementTree as ET

def get_stock_data(ticker_symbol, period="1y"):
    """Descarga datos históricos y calcula métricas de riesgo (Drawdown, Retornos)."""
    try:
        ticker = yf.Ticker(ticker_symbol)
        df = ticker.history(period=period)
        if df.empty:
            return None
        df.reset_index(inplace=True)
        df['Date'] = df['Date'].dt.tz_localize(None) 
        
        # Cálculos Quant Avanzados
        df['Daily_Return'] = df['Close'].pct_change()
        df['Cumulative_Return'] = (1 + df['Daily_Return']).cumprod()
        df['Peak'] = df['Cumulative_Return'].cummax()
        df['Drawdown'] = (df['Cumulative_Return'] - df['Peak']) / df['Peak']
        
        return df
    except Exception as e:
        print(f"Error descargando datos: {e}")
        return None

def detect_volume_anomalies(df, threshold_multiplier=2.0):
    """Filtro de anomalías de volumen."""
    if df is None or len(df) < 20:
        return pd.DataFrame()
    df['Vol_SMA_20'] = df['Volume'].rolling(window=20).mean()
    anomalies = df[df['Volume'] > (df['Vol_SMA_20'] * threshold_multiplier)].copy()
    return anomalies[['Date', 'Close', 'Volume', 'Vol_SMA_20']].dropna()

def get_fundamental_data(ticker_symbol):
    """Extrae métricas fundamentales, de valuación y consenso de analistas."""
    try:
        ticker = yf.Ticker(ticker_symbol)
        info = ticker.info
        fundamentals = {
            "Nombre": info.get("longName", "N/A"),
            "Sector": info.get("sector", "N/A"),
            "Market Cap": info.get("marketCap", 0),
            "P/E Ratio": round(info.get("trailingPE", 0), 2) if info.get("trailingPE") else "N/A",
            "EPS (TTM)": info.get("trailingEps", "N/A"),
            "Dividend Yield": round(info.get("dividendYield", 0) * 100, 2) if info.get("dividendYield") else "N/A",
            "Margen EBITDA": f"{round(info.get('ebitdaMargins', 0) * 100, 2)}%" if info.get('ebitdaMargins') else "N/A",
            "Margen Bruto": f"{round(info.get('grossMargins', 0) * 100, 2)}%" if info.get('grossMargins') else "N/A",
            "Beta": info.get("beta", "N/A"),
            # Datos de Consenso de Wall Street
            "Current Price": info.get("currentPrice", info.get("regularMarketPrice", None)),
            "Target Low": info.get("targetLowPrice", None),
            "Target Mean": info.get("targetMeanPrice", None),
            "Target High": info.get("targetHighPrice", None),
            "Recomendacion": str(info.get("recommendationKey", "N/A")).replace('_', ' ').title(),
            "Analistas": info.get("numberOfAnalystOpinions", "N/A")
        }
        return fundamentals
    except:
        return None

def get_seasonality_matrix(df):
    """Genera una matriz de retornos promedio por mes para el Heatmap."""
    if df is None or df.empty:
        return None
    df_temp = df.copy()
    df_temp['Year'] = df_temp['Date'].dt.year
    df_temp['Month'] = df_temp['Date'].dt.month
    
    # Pivot table de retornos
    pivot = df_temp.pivot_table(values='Daily_Return', index='Year', columns='Month', aggfunc='sum') * 100
    return pivot

def get_smart_news(ticker_symbol):
    """Obtiene RSS y aplica un modelo léxico ligero de NLP para Sentimiento."""
    bullish_words = ['surge', 'jump', 'up', 'buy', 'growth', 'beat', 'profit', 'upgrade', 'high', 'dividend', 'soars']
    bearish_words = ['drop', 'fall', 'down', 'sell', 'loss', 'miss', 'lawsuit', 'downgrade', 'low', 'plunges', 'warning']
    
    try:
        url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={ticker_symbol}&region=US&lang=en-US"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            xml_data = response.read()
            
        root = ET.fromstring(xml_data)
        news_list = []
        
        for item in root.findall('./channel/item')[:6]:
            title = item.find('title').text
            link = item.find('link').text
            
            # NLP Scoring Básico
            title_lower = title.lower()
            bull_score = sum(1 for word in bullish_words if word in title_lower)
            bear_score = sum(1 for word in bearish_words if word in title_lower)
            
            if bull_score > bear_score:
                sentiment, color = "🟢 Alcista", "#e8f5e9"
            elif bear_score > bull_score:
                sentiment, color = "🔴 Bajista", "#ffebee"
            else:
                sentiment, color = "⚪ Neutral", "#f5f5f5"
                
            news_list.append({"titulo": title, "link": link, "sentimiento": sentiment, "color": color})
            
        return news_list
    except:
        return []

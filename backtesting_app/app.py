import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import numpy as np
from datetime import date, timedelta

st.set_page_config(page_title="Backtester Yahoo Finance", layout="wide")

st.title("📈 Backtesting de Stratégie de Trading")
st.markdown("Cette application récupère les données de Yahoo Finance et simule une stratégie de croisement de moyennes mobiles (SMA).")

st.sidebar.header("Paramètres")
ticker = st.sidebar.text_input("Symbole (Ticker)", value="AAPL")
start_date = st.sidebar.date_input("Début", value=date.today() - timedelta(days=365*2))
end_date = st.sidebar.date_input("Fin", value=date.today())
short_window = st.sidebar.number_input("SMA Courte", value=20, min_value=1)
long_window = st.sidebar.number_input("SMA Longue", value=50, min_value=1)
initial_capital = st.sidebar.number_input("Capital ($)", value=10000)

@st.cache_data
def get_data(symbol, start, end):
    try:
        data = yf.download(symbol, start=start, end=end)
        if data.empty: return None
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)
        return data
    except Exception as e:
        st.error(f"Erreur : {e}")
        return None

def execute_backtest(data, short, long_w, capital):
    df = data.copy()
    df['SMA_Short'] = df['Close'].rolling(window=short).mean()
    df['SMA_Long'] = df['Close'].rolling(window=long_w).mean()
    df['Signal'] = 0.0
    df['Signal'][short:] = np.where(df['SMA_Short'][short:] > df['SMA_Long'][short:], 1.0, 0.0)
    df['Position'] = df['Signal'].diff()
    df['Market_Returns'] = df['Close'].pct_change()
    df['Strategy_Returns'] = df['Market_Returns'] * df['Signal'].shift(1)
    
    # Compléter le code de la fonction execute_backtest et ajouter la logique d'affichage
    
    # Calcul des rendements cumulés
    df['Cumulative_Market_Returns'] = (1 + df['Market_Returns']).cumprod()
    df['Cumulative_Strategy_Returns'] = (1 + df['Strategy_Returns']).cumprod()
    
    # Calcul de la valeur du portefeuille
    df['Strategy_Value'] = capital * df['Cumulative_Strategy_Returns']
    
    # Calcul des métriques de performance
    total_return = (df['Strategy_Value'].iloc[-1] - capital) / capital * 100
    
    # Nombre de transactions
    num_trades = df['Position'].abs().sum() / 2
    
    # Affichage des résultats
    st.subheader("Résultats du Backtest")
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Rendement Total de la Stratégie", f"{total_return:.2f}%")
    col2.metric("Valeur Finale du Portefeuille", f"${df['Strategy_Value'].iloc[-1]:,.2f}")
    col3.metric("Nombre de Transactions", int(num_trades))
    
    # Graphique
    st.subheader("Performance de la Stratégie vs Marché")
    fig = go.Figure()
    
    # Valeur du portefeuille de la stratégie
    fig.add_trace(go.Scatter(x=df.index, y=df['Strategy_Value'], mode='lines', name='Stratégie', line=dict(color='blue')))
    
    # Valeur du portefeuille du marché (Buy and Hold)
    market_value = capital * df['Cumulative_Market_Returns']
    fig.add_trace(go.Scatter(x=df.index, y=market_value, mode='lines', name='Marché (Buy & Hold)', line=dict(color='red')))
    
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="Valeur du Portefeuille ($)",
        hovermode="x unified",
        legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01)
    )
    st.plotly_chart(fig, use_container_width=True)
    
    # Graphique des signaux d'achat/vente
    st.subheader("Cours et Signaux de Trading")
    fig_signals = go.Figure()
    
    # Cours de clôture
    fig_signals.add_trace(go.Scatter(x=df.index, y=df['Close'], mode='lines', name='Clôture', line=dict(color='black')))
    
    # SMA Courte
    fig_signals.add_trace(go.Scatter(x=df.index, y=df['SMA_Short'], mode='lines', name=f'SMA {short}', line=dict(color='orange')))
    
    # SMA Longue
    fig_signals.add_trace(go.Scatter(x=df.index, y=df['SMA_Long'], mode='lines', name=f'SMA {long_w}', line=dict(color='purple')))
    
    # Signaux d'achat (Position change de 0 à 1)
    buy_signals = df[df['Position'] == 1.0]
    fig_signals.add_trace(go.Scatter(
        x=buy_signals.index, 
        y=buy_signals['Close'], 
        mode='markers', 
        name='Achat', 
        marker=dict(symbol='triangle-up', size=10, color='green')
    ))
    
    # Signaux de vente (Position change de 1 à -1)
    sell_signals = df[df['Position'] == -1.0]
    fig_signals.add_trace(go.Scatter(
        x=sell_signals.index, 
        y=sell_signals['Close'], 
        mode='markers', 
        name='Vente', 
        marker=dict(symbol='triangle-down', size=10, color='red')
    ))
    
    fig_signals.update_layout(
        xaxis_title="Date",
        yaxis_title="Prix ($)",
        hovermode="x unified",
        legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01)
    )
    st.plotly_chart(fig_signals, use_container_width=True)

# Logique principale de l'application
data = get_data(ticker, start_date, end_date)

if data is not None:
    if short_window >= long_window:
        st.error("La fenêtre SMA Courte doit être inférieure à la fenêtre SMA Longue.")
    else:
        execute_backtest(data, short_window, long_window, initial_capital)
else:
    st.warning("Aucune donnée trouvée pour le symbole spécifié ou une erreur s'est produite lors du téléchargement.")

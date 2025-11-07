import pandas as pd
import yfinance as yf
from datetime import datetime
import os

# Parameters
period = 10
multiplier = 3
tickers_file = r"C:\Users\thata\OneDrive\Documents\23. Trading\Screener Scripts\sp500_tickers.csv"
output_folder = r"C:\Users\thata\OneDrive\Documents\23. Trading\Screener_Output"

# Make output folder if it doesn't exist
os.makedirs(output_folder, exist_ok=True)

# Function to calculate SuperTrend
def calculate_supertrend(df, period=10, multiplier=3):
    df = df.copy()
    # True Range
    df['TR'] = df[['High', 'Low', 'Close']].apply(lambda x: max(x['High'] - x['Low'],
                                                               abs(x['High'] - x['Close'].shift(1)),
                                                               abs(x['Low'] - x['Close'].shift(1))), axis=1)
    # ATR
    df['ATR'] = df['TR'].rolling(period, min_periods=1).mean()

    # Basic Bands
    df['UpperBasic'] = ((df['High'] + df['Low']) / 2) + multiplier * df['ATR']
    df['LowerBasic'] = ((df['High'] + df['Low']) / 2) - multiplier * df['ATR']

    # Final Bands
    df['UpperBand'] = df['UpperBasic']
    df['LowerBand'] = df['LowerBasic']
    for i in range(1, len(df)):
        if df['Close'][i-1] <= df['UpperBand'][i-1]:
            df['UpperBand'][i] = min(df['UpperBasic'][i], df['UpperBand'][i-1])
        else:
            df['UpperBand'][i] = df['UpperBasic'][i]
        if df['Close'][i-1] >= df['LowerBand'][i-1]:
            df['LowerBand'][i] = max(df['LowerBasic'][i], df['LowerBand'][i-1])
        else:
            df['LowerBand'][i] = df['LowerBasic'][i]

    # SuperTrend
    df['Supertrend'] = 0.0
    df['Trend'] = ""
    for i in range(len(df)):
        if i == 0:
            df['Supertrend'][i] = df['UpperBand'][i]
            df['Trend'][i] = "Bearish"
        else:
            if df['Close'][i] > df['UpperBand'][i-1]:
                df['Supertrend'][i] = df['LowerBand'][i]
                df['Trend'][i] = "Bullish"
            elif df['Close'][i] < df['LowerBand'][i-1]:
                df['Supertrend'][i] = df['UpperBand'][i]
                df['Trend'][i] = "Bearish"
            else:
                df['Supertrend'][i] = df['Supertrend'][i-1]
                df['Trend'][i] = df['Trend'][i-1]
    return df[['Date', 'Close', 'Supertrend', 'Trend']]

# Read tickers from CSV
tickers_df = pd.read_csv(tickers_file)
tickers = tickers_df['Ticker'].tolist()

all_signals = []

for ticker in tickers:
    try:
        df = yf.download(ticker, period="6mo", interval="1d", progress=False)
        if df.empty:
            continue

        # Keep only necessary columns and flatten to Series
        df = df[['High', 'Low', 'Close']].copy()
        df['High'] = df['High'].squeeze()
        df['Low'] = df['Low'].squeeze()
        df['Close'] = df['Close'].squeeze()
        df.reset_index(inplace=True)
        df['Date'] = df['Date'].dt.strftime('%d/%m/%y')

        signals = calculate_supertrend(df, period, multiplier)
        if not signals.empty:
            last_signal = signals.iloc[-1]
            all_signals.append({
                'Ticker': ticker,
                'Date': last_signal['Date'],
                'Close': last_signal['Close'],
                'Trend': last_signal['Trend']
            })
    except Exception as e:
        print(f"⚠️ Error for {ticker}: {e}")

# Save to Excel with date in filename
output_file = os.path.join(output_folder, f"supertrend_signals_{datetime.now().strftime('%d%m%Y')}.xlsx")
pd.DataFrame(all_signals).to_excel(output_file, index=False)

print(f"\n✅ All signals saved to {output_file}")

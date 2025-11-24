from flask import Flask, render_template, request, jsonify
import pandas as pd
import sqlite3
import json
from datetime import datetime
import os
from collections import defaultdict


app = Flask(__name__)

# Chargement initial des données
def load_orderbook_data():
    """Charge les données de l'orderbook depuis la base SQLite"""
    if not os.path.exists('orderbook.db'):
        # Si la base n'existe pas, essayer d'en créer une à partir des données brutes
        from backend.scripts.import_raw import import_raw_data
        if os.path.exists('mock/raw_data.json'):
            import_raw_data('mock/raw_data.json', 'orderbook.db')

    conn = sqlite3.connect('orderbook.db')
    df = pd.read_sql_query("SELECT * FROM orderbook ORDER BY timestamp", conn)
    conn.close()

    # Convertir les dates et ajouter des colonnes calculées
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['date'] = df['timestamp'].dt.date
    df['time'] = df['timestamp'].dt.time.astype(str)  # Convert time to string for JSON serialization

    # Calcul du spread si bid et ask sont disponibles
    df['spread'] = df['ask'] - df['bid']
    df['spread_pct'] = ((df['ask'] - df['bid']) / df['bid'] * 100).round(2) if df['bid'].notna().any() else None

    return df

# Charger les données au démarrage
orderbook_data = load_orderbook_data()


@app.route('/')
def index():
    """Page principale de l'interface"""
    return render_template('index.html')


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'message': 'Orderbook Explorer API is running'})


@app.route('/api/data')
def get_data():
    """API endpoint pour récupérer les données filtrées et triées"""
    global orderbook_data
    
    # Paramètres de filtrage
    filters = {}
    if request.args.get('underlying'):
        filters['underlying_ticker'] = request.args.get('underlying')
    if request.args.get('strategy'):
        filters['strategy'] = request.args.get('strategy')
    if request.args.get('strategy_signature'):
        filters['strategy_signature'] = request.args.get('strategy_signature')
    if request.args.get('trader'):
        filters['trader_last_name'] = request.args.get('trader')
    if request.args.get('firm'):
        filters['trader_firm_name'] = request.args.get('firm')
    if request.args.get('min_price'):
        filters['min_ref_price'] = float(request.args.get('min_price'))
    if request.args.get('max_price'):
        filters['max_ref_price'] = float(request.args.get('max_price'))
    
    # Paramètres de tri
    sort_by = request.args.get('sort_by', 'timestamp')
    sort_order = request.args.get('sort_order', 'desc')  # 'asc' or 'desc'
    
    # Appliquer les filtres
    filtered_data = orderbook_data.copy()

    for col, val in filters.items():
        if col == 'min_ref_price':
            filtered_data = filtered_data[filtered_data['ref_price'] >= val]
        elif col == 'max_ref_price':
            filtered_data = filtered_data[filtered_data['ref_price'] <= val]
        else:
            filtered_data = filtered_data[filtered_data[col] == val]
    
    # Appliquer le tri
    if sort_by in filtered_data.columns:
        ascending = sort_order == 'asc'
        filtered_data = filtered_data.sort_values(by=sort_by, ascending=ascending)
    
    # Limiter le nombre de résultats pour la performance
    limit = int(request.args.get('limit', 100))
    filtered_data = filtered_data.head(limit)

    # Convertir pour JSON et gérer les valeurs NaN
    import numpy as np
    filtered_data = filtered_data.replace({np.nan: None})
    result = filtered_data.to_dict('records')

    # Ajouter des métadonnées
    metadata = {
        'total_records': len(orderbook_data),
        'filtered_records': len(filtered_data),
        'unique_underlyings': orderbook_data['underlying_ticker'].dropna().unique().tolist(),
        'unique_strategies': orderbook_data['strategy'].dropna().unique().tolist(),
        'unique_strategy_signatures': orderbook_data['strategy_signature'].dropna().unique().tolist(),
        'unique_traders': orderbook_data['trader_last_name'].dropna().unique().tolist(),
        'unique_firms': orderbook_data['trader_firm_name'].dropna().unique().tolist(),
        'price_range': {
            'min': float(orderbook_data['ref_price'].min()) if orderbook_data['ref_price'].notna().any() else 0,
            'max': float(orderbook_data['ref_price'].max()) if orderbook_data['ref_price'].notna().any() else 0
        }
    }

    return jsonify({
        'data': result,
        'metadata': metadata
    })


@app.route('/api/summary')
def get_summary():
    """API endpoint pour les résumés statistiques"""
    global orderbook_data
    
    # Résumé par trader
    trader_summary = orderbook_data.groupby('trader_last_name').agg({
        'trade_id': 'count',
        'ref_price': ['mean', 'min', 'max'],
        'bid': 'mean',
        'ask': 'mean'
    }).round(2).reset_index()
    trader_summary.columns = ['trader', 'count', 'avg_price', 'min_price', 'max_price', 'avg_bid', 'avg_ask']
    
    # Résumé par underlying
    underlying_summary = orderbook_data.groupby('underlying_ticker').agg({
        'trade_id': 'count',
        'ref_price': ['mean', 'min', 'max']
    }).round(2).reset_index()
    underlying_summary.columns = ['underlying', 'count', 'avg_price', 'min_price', 'max_price']
    
    # Résumé par stratégie
    strategy_summary = orderbook_data.groupby('strategy').agg({
        'trade_id': 'count',
        'ref_price': ['mean', 'min', 'max']
    }).round(2).reset_index()
    strategy_summary.columns = ['strategy', 'count', 'avg_price', 'min_price', 'max_price']
    
    # Gérer les valeurs NaN dans les résumés
    import numpy as np
    trader_summary = trader_summary.replace({np.nan: None})
    underlying_summary = underlying_summary.replace({np.nan: None})
    strategy_summary = strategy_summary.replace({np.nan: None})

    return jsonify({
        'traders': trader_summary.to_dict('records'),
        'underlyings': underlying_summary.to_dict('records'),
        'strategies': strategy_summary.to_dict('records')
    })


if __name__ == '__main__':
    app.run(debug=True, port=5001)
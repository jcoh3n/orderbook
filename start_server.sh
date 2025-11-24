#!/bin/bash
# Startup script for Orderbook Explorer

echo "🚀 Starting Orderbook Explorer..."
echo " "

# Check if orderbook.db exists, if not create it
if [ ! -f "orderbook.db" ]; then
    echo "📦 Creating orderbook database from raw data..."
    python3 -c "
from backend.scripts.import_raw import import_raw_data
imported = import_raw_data('mock/raw_data.json', 'orderbook.db')
print(f'✅ Created database with {imported} records')
"
fi

echo "🌐 Starting web server on http://localhost:5001"
echo "💡 Open your browser and navigate to http://localhost:5001"
echo "💡 Press Ctrl+C to stop the server"
echo " "

python3 run_web_interface.py
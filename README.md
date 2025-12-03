# 🛡️ Crypto Anti-Scam Scanner

A real-time cryptocurrency address scanner that checks Ethereum and Bitcoin addresses for potential scams, risks, and reputation analysis.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Django](https://img.shields.io/badge/Django-5.2-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ✨ Features

- **ETH Address Scanning** - Balance, transactions, token holdings via Etherscan & Ethplorer
- **BTC Address Scanning** - Balance, transaction history via Blockchain.com & Mempool.space
- **Risk Assessment** - Automated risk scoring based on transaction patterns
- **Real-time Prices** - USD conversion via CoinGecko API
- **Caching** - 5-minute cache to reduce API calls
- **Modern UI** - Responsive design with Tailwind CSS

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/crypto-scanner.git
cd crypto-scanner

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Run migrations
python manage.py migrate

# Start development server
python manage.py runserver
```

Open http://127.0.0.1:8000 in your browser.

## 🔑 API Keys (Optional)

For better rate limits, add API keys to `.env`:

| Service | Get Key | Purpose |
|---------|---------|---------|
| Etherscan | [etherscan.io/apis](https://etherscan.io/apis) | ETH balance & transactions |
| Ethplorer | [ethplorer.io](https://ethplorer.io) | Token data (use `freekey` for free tier) |
| BlockCypher | [blockcypher.com](https://www.blockcypher.com) | BTC data |

## 📡 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Landing page with scanner UI |
| `/api/eth/<address>/` | GET | Scan Ethereum address |
| `/api/btc/<address>/` | GET | Scan Bitcoin address |
| `/api/scan/` | POST | Universal scan (auto-detect) |
| `/api/market/<coin>/` | GET | Get market data (ETH/BTC) |
| `/api/health/` | GET | Health check |

### Example Response

```json
{
  "status": "success",
  "address": "0x...",
  "coin": "ETH",
  "balance": 1.234567,
  "balance_usd": 4567.89,
  "transactions": 150,
  "token_count": 12,
  "reputation_score": 75,
  "risk": "Low",
  "warnings": [],
  "analysis": ["✅ Active address with significant history"],
  "source": "Etherscan + Ethplorer"
}
```

## 🏗️ Project Structure

```
coreScaner/
├── coreScaner/          # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── ScanerCryptoAPI/     # Main application
│   ├── models.py        # Database models
│   ├── views.py         # API endpoints
│   ├── services.py      # Blockchain API integrations
│   └── urls.py          # App routes
├── templates/
│   └── scan.html        # Frontend UI
├── static/              # Static files
├── .env.example         # Environment template
├── requirements.txt     # Dependencies
├── Procfile            # Heroku deployment
└── README.md
```

## 🚀 Deployment

### Heroku

```bash
# Login to Heroku
heroku login

# Create app
heroku create your-app-name

# Set environment variables
heroku config:set DEBUG=False
heroku config:set SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(50))")
heroku config:set ALLOWED_HOSTS=your-app-name.herokuapp.com

# Deploy
git push heroku main

# Run migrations
heroku run python manage.py migrate
```

### Railway / Render

1. Connect your GitHub repository
2. Set environment variables from `.env.example`
3. Deploy automatically

## 🛠️ Tech Stack

- **Backend:** Django 5.2, Python 3.11+
- **Frontend:** Tailwind CSS, Vanilla JS
- **APIs:** Etherscan, Ethplorer, Blockchain.com, Mempool.space, CoinGecko
- **Database:** SQLite (dev) / PostgreSQL (prod)

## 📝 License

MIT License - feel free to use this project for any purpose.

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

**⚠️ Disclaimer:** This tool is for educational purposes. Always do your own research before making any financial decisions.

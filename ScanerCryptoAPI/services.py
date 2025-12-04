"""
Crypto Scanner Services - Real API integrations for blockchain data.

Supports:
- Ethereum (ETH) via Etherscan, Ethplorer
- Binance Smart Chain (BSC) via BscScan
- Polygon (MATIC) via Polygonscan
- Bitcoin (BTC) via BlockCypher, Blockchair, Blockchain.com, Mempool.space
- Smart Contract Analysis via Gemini AI
- Market data via CoinGecko (free, no API key)
"""

import os
import re
import logging
import requests
from typing import Dict, Any, Optional
from datetime import datetime
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class CryptoScanner:
    """Main scanner class for cryptocurrency address analysis."""

    def __init__(self):
        # API Keys
        self.etherscan_api_key = getattr(settings, 'ETHERSCAN_API_KEY', '')
        self.bscscan_api_key = getattr(settings, 'BSCSCAN_API_KEY', '')
        self.polygonscan_api_key = getattr(settings, 'POLYGONSCAN_API_KEY', '')
        self.blockchair_api_key = getattr(settings, 'BLOCKCHAIR_API_KEY', '')
        self.blockcypher_api_key = getattr(settings, 'BLOCKCYPHER_API_KEY', '')
        self.ethplorer_api_key = getattr(settings, 'ETHPLORER_API_KEY', 'freekey')
        self.gemini_api_key = getattr(settings, 'GEMINI_API_KEY', '')

        self.timeout = 10
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'CryptoScanner/1.0'
        })

        # Chain API endpoints
        self.chain_apis = {
            'eth': {'url': 'https://api.etherscan.io/api', 'key': self.etherscan_api_key},
            'bsc': {'url': 'https://api.bscscan.com/api', 'key': self.bscscan_api_key},
            'polygon': {'url': 'https://api.polygonscan.com/api', 'key': self.polygonscan_api_key},
        }

    # =========================================================================
    # ADDRESS VALIDATION
    # =========================================================================

    def validate_eth_address(self, address: str) -> bool:
        """Validate Ethereum address format."""
        return bool(re.match(r'^0x[a-fA-F0-9]{40}$', address))

    def validate_btc_address(self, address: str) -> bool:
        """Validate Bitcoin address format (Legacy, SegWit, Bech32)."""
        if re.match(r'^1[a-km-zA-HJ-NP-Z1-9]{25,34}$', address):
            return True
        if re.match(r'^3[a-km-zA-HJ-NP-Z1-9]{25,34}$', address):
            return True
        if re.match(r'^bc1[a-zA-HJ-NP-Z0-9]{25,90}$', address):
            return True
        return False

    def detect_address_type(self, address: str) -> Optional[str]:
        """Auto-detect address type (ETH or BTC)."""
        if self.validate_eth_address(address):
            return 'ETH'
        if self.validate_btc_address(address):
            return 'BTC'
        return None

    # =========================================================================
    # ETHEREUM SCANNING
    # =========================================================================

    def scan_eth(self, address: str) -> Dict[str, Any]:
        """Scan Ethereum address using multiple APIs."""
        if not self.validate_eth_address(address):
            return {
                "status": "error",
                "error": "Invalid Ethereum address format",
                "address": address,
                "coin": "ETH"
            }

        result = {
            "status": "success",
            "address": address,
            "coin": "ETH",
            "valid": True,
            "balance": 0,
            "balance_usd": 0,
            "transactions": 0,
            "token_count": 0,
            "reputation_score": 50,
            "risk": "Medium",
            "scam_reports": 0,
            "warnings": [],
            "analysis": [],
            "first_seen": None,
            "last_seen": None,
            "source": "Etherscan + Ethplorer"
        }

        # 1. Get balance from Etherscan
        try:
            balance_data = self._etherscan_get_balance(address)
            if balance_data:
                result["balance"] = balance_data
                result["analysis"].append(f"💰 Balance: {balance_data:.6f} ETH")
        except Exception as e:
            logger.warning(f"Etherscan balance error: {e}")
            result["warnings"].append("Could not fetch balance from Etherscan")

        # 2. Get transaction count from Etherscan
        try:
            tx_data = self._etherscan_get_transactions(address)
            if tx_data:
                result["transactions"] = tx_data.get("count", 0)
                result["first_seen"] = tx_data.get("first_tx")
                result["last_seen"] = tx_data.get("last_tx")
                if result["first_seen"]:
                    result["analysis"].append(f"📅 First activity: {result['first_seen']}")
                if result["last_seen"]:
                    result["analysis"].append(f"🕐 Last activity: {result['last_seen']}")
        except Exception as e:
            logger.warning(f"Etherscan transactions error: {e}")

        # 3. Get token info from Ethplorer
        try:
            ethplorer_data = self._ethplorer_get_address_info(address)
            if ethplorer_data:
                result["token_count"] = ethplorer_data.get("token_count", 0)
                if result["token_count"] > 0:
                    result["analysis"].append(f"🪙 Holds {result['token_count']} different tokens")
        except Exception as e:
            logger.warning(f"Ethplorer error: {e}")

        # 4. Get ETH price for USD conversion
        try:
            eth_price = self._coingecko_get_price("ethereum")
            if eth_price and result["balance"] > 0:
                result["balance_usd"] = round(result["balance"] * eth_price, 2)
                result["analysis"].append(f"💵 Value: ~${result['balance_usd']:,.2f} USD")
        except Exception as e:
            logger.warning(f"CoinGecko price error: {e}")

        # 5. Calculate risk score
        result = self._calculate_eth_risk(result)

        return result

    def _etherscan_get_balance(self, address: str) -> Optional[float]:
        """Get ETH balance from Etherscan API."""
        url = "https://api.etherscan.io/api"
        params = {
            "module": "account",
            "action": "balance",
            "address": address,
            "tag": "latest",
            "apikey": self.etherscan_api_key or ""
        }

        response = self.session.get(url, params=params, timeout=self.timeout)
        if response.status_code == 200:
            data = response.json()
            if data.get("status") == "1":
                balance_wei = int(data.get("result", 0))
                return balance_wei / 10**18
        return None

    def _etherscan_get_transactions(self, address: str) -> Optional[Dict]:
        """Get transaction list from Etherscan API."""
        url = "https://api.etherscan.io/api"
        params = {
            "module": "account",
            "action": "txlist",
            "address": address,
            "startblock": 0,
            "endblock": 99999999,
            "page": 1,
            "offset": 100,
            "sort": "asc",
            "apikey": self.etherscan_api_key or ""
        }

        response = self.session.get(url, params=params, timeout=self.timeout)
        if response.status_code == 200:
            data = response.json()
            if data.get("status") == "1":
                txs = data.get("result", [])
                if txs:
                    first_tx = datetime.fromtimestamp(int(txs[0]["timeStamp"])).strftime("%Y-%m-%d")
                    last_tx = datetime.fromtimestamp(int(txs[-1]["timeStamp"])).strftime("%Y-%m-%d")
                    return {
                        "count": len(txs),
                        "first_tx": first_tx,
                        "last_tx": last_tx
                    }
        return {"count": 0}

    def _ethplorer_get_address_info(self, address: str) -> Optional[Dict]:
        """Get address info from Ethplorer API."""
        url = f"https://api.ethplorer.io/getAddressInfo/{address}"
        params = {"apiKey": self.ethplorer_api_key}

        response = self.session.get(url, params=params, timeout=self.timeout)
        if response.status_code == 200:
            data = response.json()
            tokens = data.get("tokens", [])
            return {
                "token_count": len(tokens),
                "tokens": tokens[:10]
            }
        return None

    def _calculate_eth_risk(self, result: Dict) -> Dict:
        """Calculate risk score for ETH address."""
        score = 50
        risk = "Medium"

        tx_count = result.get("transactions", 0)
        balance = result.get("balance", 0)
        token_count = result.get("token_count", 0)

        if tx_count == 0:
            risk = "Unknown"
            result["warnings"].append("⚠️ No transaction history found")
            result["analysis"].append("🔍 This address has no recorded transactions")
        elif tx_count < 5:
            score -= 15
            result["warnings"].append("⚠️ Very few transactions - new or inactive address")
        elif tx_count > 100:
            score += 20
            result["analysis"].append("✅ Active address with significant history")
        elif tx_count > 50:
            score += 10

        if balance > 1:
            score += 15
        elif balance > 0.1:
            score += 10
        elif balance == 0 and tx_count > 50:
            score -= 10
            result["warnings"].append("⚠️ High activity but zero balance - possible drain")

        if token_count > 5:
            score += 5

        if score >= 70:
            risk = "Low"
        elif score >= 40:
            risk = "Medium"
        else:
            risk = "High"

        result["reputation_score"] = min(100, max(0, score))
        result["risk"] = risk

        return result

    # =========================================================================
    # BITCOIN SCANNING
    # =========================================================================

    def scan_btc(self, address: str) -> Dict[str, Any]:
        """Scan Bitcoin address using multiple APIs."""
        if not self.validate_btc_address(address):
            return {
                "status": "error",
                "error": "Invalid Bitcoin address format",
                "address": address,
                "coin": "BTC"
            }

        result = {
            "status": "success",
            "address": address,
            "coin": "BTC",
            "valid": True,
            "balance": 0,
            "balance_usd": 0,
            "transactions": 0,
            "reputation_score": 50,
            "risk": "Medium",
            "scam_reports": 0,
            "warnings": [],
            "analysis": [],
            "first_seen": None,
            "last_seen": None,
            "total_received": 0,
            "total_sent": 0,
            "source": "BlockCypher"
        }

        # Try BlockCypher first (if API key available)
        if self.blockcypher_api_key:
            blockcypher_data = self._blockcypher_get_address(address)
            if blockcypher_data:
                result.update(blockcypher_data)
                result["source"] = "BlockCypher"
            else:
                self._btc_fallback_scan(address, result)
        else:
            self._btc_fallback_scan(address, result)

        # Get BTC price for USD conversion
        try:
            btc_price = self._coingecko_get_price("bitcoin")
            if btc_price and result["balance"] > 0:
                result["balance_usd"] = round(result["balance"] * btc_price, 2)
                result["analysis"].append(f"💵 Value: ~${result['balance_usd']:,.2f} USD")
        except Exception as e:
            logger.warning(f"CoinGecko price error: {e}")

        # Calculate risk score
        result = self._calculate_btc_risk(result)

        return result

    def _btc_fallback_scan(self, address: str, result: Dict) -> None:
        """Fallback BTC scanning using free APIs."""
        blockchair_data = self._blockchair_get_address(address)
        if blockchair_data:
            result.update(blockchair_data)
            result["source"] = "Blockchair"
        else:
            mempool_data = self._mempool_get_address(address)
            if mempool_data:
                result.update(mempool_data)
                result["source"] = "Mempool.space"
            else:
                blockchain_data = self._blockchain_get_address(address)
                if blockchain_data:
                    result.update(blockchain_data)
                    result["source"] = "Blockchain.com"

    def _blockcypher_get_address(self, address: str) -> Optional[Dict]:
        """Get BTC address info from BlockCypher API."""
        url = f"https://api.blockcypher.com/v1/btc/main/addrs/{address}"
        params = {}
        if self.blockcypher_api_key:
            params["token"] = self.blockcypher_api_key

        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()

                balance_sat = data.get("final_balance", 0)
                tx_count = data.get("n_tx", 0)
                total_received = data.get("total_received", 0)
                total_sent = data.get("total_sent", 0)

                result = {
                    "balance": balance_sat / 10**8,
                    "transactions": tx_count,
                    "total_received": total_received / 10**8,
                    "total_sent": total_sent / 10**8,
                    "analysis": [f"💰 Balance: {balance_sat / 10**8:.8f} BTC"]
                }

                unconfirmed = data.get("unconfirmed_balance", 0)
                if unconfirmed != 0:
                    result["analysis"].append(f"⏳ Unconfirmed: {unconfirmed / 10**8:.8f} BTC")

                return result
        except Exception as e:
            logger.warning(f"BlockCypher error: {e}")
        return None

    def _blockchair_get_address(self, address: str) -> Optional[Dict]:
        """Get BTC address info from Blockchair API."""
        url = f"https://api.blockchair.com/bitcoin/dashboards/address/{address}"
        headers = {}
        if self.blockchair_api_key:
            headers["X-API-Key"] = self.blockchair_api_key

        try:
            response = self.session.get(url, headers=headers, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                addr_data = data.get("data", {}).get(address, {})
                address_info = addr_data.get("address", {})

                balance_sat = address_info.get("balance", 0)
                tx_count = address_info.get("transaction_count", 0)
                received = address_info.get("received", 0)
                spent = address_info.get("spent", 0)
                first_seen = address_info.get("first_seen_receiving")
                last_seen = address_info.get("last_seen_receiving")

                result = {
                    "balance": balance_sat / 10**8,
                    "transactions": tx_count,
                    "total_received": received / 10**8,
                    "total_sent": spent / 10**8,
                    "analysis": [f"💰 Balance: {balance_sat / 10**8:.8f} BTC"]
                }

                if first_seen:
                    result["first_seen"] = first_seen[:10]
                    result["analysis"].append(f"📅 First activity: {first_seen[:10]}")
                if last_seen:
                    result["last_seen"] = last_seen[:10]
                    result["analysis"].append(f"🕐 Last activity: {last_seen[:10]}")

                return result
        except Exception as e:
            logger.warning(f"Blockchair error: {e}")
        return None

    def _mempool_get_address(self, address: str) -> Optional[Dict]:
        """Get BTC address info from Mempool.space API."""
        url = f"https://mempool.space/api/address/{address}"

        try:
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()

                chain_stats = data.get("chain_stats", {})
                funded = chain_stats.get("funded_txo_sum", 0)
                spent = chain_stats.get("spent_txo_sum", 0)
                balance_sat = funded - spent
                tx_count = chain_stats.get("tx_count", 0)

                return {
                    "balance": balance_sat / 10**8,
                    "transactions": tx_count,
                    "total_received": funded / 10**8,
                    "total_sent": spent / 10**8,
                    "analysis": [f"💰 Balance: {balance_sat / 10**8:.8f} BTC"]
                }
        except Exception as e:
            logger.warning(f"Mempool.space error: {e}")
        return None

    def _blockchain_get_address(self, address: str) -> Optional[Dict]:
        """Get BTC address info from Blockchain.com API."""
        url = f"https://blockchain.info/rawaddr/{address}"

        try:
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()

                balance_sat = data.get("final_balance", 0)
                tx_count = data.get("n_tx", 0)
                total_received = data.get("total_received", 0)
                total_sent = data.get("total_sent", 0)

                return {
                    "balance": balance_sat / 10**8,
                    "transactions": tx_count,
                    "total_received": total_received / 10**8,
                    "total_sent": total_sent / 10**8,
                    "analysis": [f"💰 Balance: {balance_sat / 10**8:.8f} BTC"]
                }
        except Exception as e:
            logger.warning(f"Blockchain.com error: {e}")
        return None

    def _calculate_btc_risk(self, result: Dict) -> Dict:
        """Calculate risk score for BTC address."""
        score = 50
        risk = "Medium"

        tx_count = result.get("transactions", 0)
        balance = result.get("balance", 0)
        total_received = result.get("total_received", 0)

        if tx_count == 0:
            risk = "Unknown"
            result["warnings"].append("⚠️ No transaction history found")
            result["analysis"].append("🔍 This address has no recorded transactions")
        elif tx_count < 3:
            score -= 15
            result["warnings"].append("⚠️ Very few transactions")
        elif tx_count > 50:
            score += 20
            result["analysis"].append("✅ Active address with significant history")
        elif tx_count > 20:
            score += 10

        if balance > 0.1:
            score += 15
        elif balance > 0.01:
            score += 10
        elif balance == 0 and tx_count > 20:
            score -= 10
            result["warnings"].append("⚠️ High activity but zero balance")

        if total_received > 10:
            score += 10
            result["analysis"].append(f"📊 Total received: {total_received:.4f} BTC")

        if score >= 70:
            risk = "Low"
        elif score >= 40:
            risk = "Medium"
        else:
            risk = "High"

        result["reputation_score"] = min(100, max(0, score))
        result["risk"] = risk

        return result

    # =========================================================================
    # MARKET DATA (CoinGecko - Free API)
    # =========================================================================

    def _coingecko_get_price(self, coin_id: str) -> Optional[float]:
        """Get current price from CoinGecko."""
        cache_key = f"price_{coin_id}"
        cached_price = cache.get(cache_key)
        if cached_price:
            return cached_price

        url = "https://api.coingecko.com/api/v3/simple/price"
        params = {
            "ids": coin_id,
            "vs_currencies": "usd"
        }

        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                price = data.get(coin_id, {}).get("usd")
                if price:
                    cache.set(cache_key, price, timeout=60)
                    return price
        except Exception as e:
            logger.warning(f"CoinGecko error: {e}")
        return None

    def get_market_data(self, coin: str = "ETH") -> Dict[str, Any]:
        """Get market data for a cryptocurrency."""
        coin_id = "ethereum" if coin.upper() == "ETH" else "bitcoin"

        url = f"https://api.coingecko.com/api/v3/coins/{coin_id}"
        params = {
            "localization": "false",
            "tickers": "false",
            "community_data": "false",
            "developer_data": "false"
        }

        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                market_data = data.get("market_data", {})

                return {
                    "status": "success",
                    "coin": coin.upper(),
                    "name": data.get("name"),
                    "symbol": data.get("symbol", "").upper(),
                    "price_usd": market_data.get("current_price", {}).get("usd"),
                    "price_change_24h": market_data.get("price_change_percentage_24h"),
                    "market_cap": market_data.get("market_cap", {}).get("usd"),
                    "volume_24h": market_data.get("total_volume", {}).get("usd"),
                    "ath": market_data.get("ath", {}).get("usd"),
                    "ath_date": market_data.get("ath_date", {}).get("usd"),
                }
        except Exception as e:
            logger.error(f"Market data error: {e}")

        return {"status": "error", "error": "Could not fetch market data"}

    # =========================================================================
    # MULTI-CHAIN SCANNING (BSC, Polygon)
    # =========================================================================

    def scan_chain(self, address: str, chain: str = "eth") -> Dict[str, Any]:
        """
        Scan address on specified chain (eth, bsc, polygon).
        Uses same address format as Ethereum (0x...).
        """
        chain = chain.lower()
        if chain not in self.chain_apis:
            return {"status": "error", "error": f"Unsupported chain: {chain}"}

        if not self.validate_eth_address(address):
            return {
                "status": "error",
                "error": "Invalid address format",
                "address": address,
                "chain": chain.upper()
            }

        chain_config = self.chain_apis[chain]
        chain_names = {"eth": "Ethereum", "bsc": "BSC", "polygon": "Polygon"}
        native_tokens = {"eth": "ETH", "bsc": "BNB", "polygon": "MATIC"}
        coingecko_ids = {"eth": "ethereum", "bsc": "binancecoin", "polygon": "matic-network"}

        result = {
            "status": "success",
            "address": address,
            "chain": chain.upper(),
            "coin": native_tokens[chain],
            "valid": True,
            "balance": 0,
            "balance_usd": 0,
            "transactions": 0,
            "token_count": 0,
            "reputation_score": 50,
            "risk": "Medium",
            "warnings": [],
            "analysis": [],
            "first_seen": None,
            "last_seen": None,
            "source": f"{chain_names[chain]}Scan"
        }

        # Get balance
        try:
            params = {
                "module": "account",
                "action": "balance",
                "address": address,
                "tag": "latest",
                "apikey": chain_config['key'] or ""
            }
            response = self.session.get(chain_config['url'], params=params, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "1":
                    balance_wei = int(data.get("result", 0))
                    result["balance"] = balance_wei / 10**18
                    result["analysis"].append(f"💰 Balance: {result['balance']:.6f} {native_tokens[chain]}")
        except Exception as e:
            logger.warning(f"{chain} balance error: {e}")

        # Get transactions
        try:
            params = {
                "module": "account",
                "action": "txlist",
                "address": address,
                "startblock": 0,
                "endblock": 99999999,
                "page": 1,
                "offset": 100,
                "sort": "asc",
                "apikey": chain_config['key'] or ""
            }
            response = self.session.get(chain_config['url'], params=params, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "1":
                    txs = data.get("result", [])
                    if txs:
                        result["transactions"] = len(txs)
                        result["first_seen"] = datetime.fromtimestamp(int(txs[0]["timeStamp"])).strftime("%Y-%m-%d")
                        result["last_seen"] = datetime.fromtimestamp(int(txs[-1]["timeStamp"])).strftime("%Y-%m-%d")
        except Exception as e:
            logger.warning(f"{chain} transactions error: {e}")

        # Get token count
        try:
            params = {
                "module": "account",
                "action": "tokentx",
                "address": address,
                "page": 1,
                "offset": 100,
                "apikey": chain_config['key'] or ""
            }
            response = self.session.get(chain_config['url'], params=params, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "1":
                    tokens = set()
                    for tx in data.get("result", []):
                        tokens.add(tx.get("contractAddress"))
                    result["token_count"] = len(tokens)
                    if result["token_count"] > 0:
                        result["analysis"].append(f"🪙 Interacted with {result['token_count']} tokens")
        except Exception as e:
            logger.warning(f"{chain} token error: {e}")

        # Get price
        try:
            price = self._coingecko_get_price(coingecko_ids[chain])
            if price and result["balance"] > 0:
                result["balance_usd"] = round(result["balance"] * price, 2)
                result["analysis"].append(f"💵 Value: ~${result['balance_usd']:,.2f} USD")
        except Exception as e:
            logger.warning(f"Price error: {e}")

        # Calculate risk
        result = self._calculate_eth_risk(result)

        return result

    # =========================================================================
    # SMART CONTRACT ANALYSIS
    # =========================================================================

    def analyze_contract(self, address: str, chain: str = "eth") -> Dict[str, Any]:
        """
        Analyze smart contract for security issues.
        Fetches source code and uses AI for analysis.
        """
        chain = chain.lower()
        if chain not in self.chain_apis:
            return {"status": "error", "error": f"Unsupported chain: {chain}"}

        if not self.validate_eth_address(address):
            return {"status": "error", "error": "Invalid contract address"}

        result = {
            "status": "success",
            "address": address,
            "chain": chain.upper(),
            "contract_name": None,
            "verified": False,
            "source_code": None,
            "is_proxy": False,
            "implementation": None,
            "security_score": None,
            "vulnerabilities": [],
            "warnings": [],
            "analysis": [],
            "ai_report": None
        }

        chain_config = self.chain_apis[chain]

        # Fetch contract source code
        try:
            params = {
                "module": "contract",
                "action": "getsourcecode",
                "address": address,
                "apikey": chain_config['key'] or ""
            }
            response = self.session.get(chain_config['url'], params=params, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "1" and data.get("result"):
                    contract_data = data["result"][0]
                    source_code = contract_data.get("SourceCode", "")

                    if source_code:
                        result["verified"] = True
                        result["source_code"] = source_code[:5000]  # Limit for display
                        result["contract_name"] = contract_data.get("ContractName", "Unknown")
                        result["analysis"].append(f"✅ Contract verified: {result['contract_name']}")

                        # Check for proxy
                        if contract_data.get("Proxy") == "1":
                            result["is_proxy"] = True
                            result["implementation"] = contract_data.get("Implementation")
                            result["analysis"].append(f"🔄 Proxy contract → Implementation: {result['implementation']}")

                        # Basic vulnerability detection
                        result["vulnerabilities"] = self._detect_vulnerabilities(source_code)

                        # AI Analysis if Gemini key available
                        if self.gemini_api_key:
                            ai_result = self._gemini_analyze_contract(source_code)
                            if ai_result:
                                result["ai_report"] = ai_result.get("report")
                                result["security_score"] = ai_result.get("score")
                        else:
                            result["warnings"].append("⚠️ AI analysis unavailable (no Gemini API key)")
                            # Calculate basic score
                            result["security_score"] = self._calculate_contract_score(result["vulnerabilities"])
                    else:
                        result["verified"] = False
                        result["warnings"].append("⚠️ Contract source code not verified")
                        result["analysis"].append("🔍 Cannot analyze unverified contracts")
        except Exception as e:
            logger.error(f"Contract fetch error: {e}")
            result["status"] = "error"
            result["error"] = str(e)

        return result

    def _detect_vulnerabilities(self, source_code: str) -> list:
        """Basic vulnerability detection in Solidity code."""
        vulnerabilities = []

        patterns = {
            "reentrancy": (r"\.call\{value:", "Potential reentrancy vulnerability"),
            "tx_origin": (r"tx\.origin", "tx.origin usage (phishing risk)"),
            "selfdestruct": (r"selfdestruct|suicide", "selfdestruct found (can destroy contract)"),
            "delegatecall": (r"delegatecall", "delegatecall usage (potential security risk)"),
            "unchecked_call": (r"\.call\(|\.send\(", "Unchecked low-level call"),
            "timestamp": (r"block\.timestamp|now", "Timestamp dependence"),
            "assembly": (r"assembly\s*\{", "Inline assembly usage"),
            "mint_function": (r"function\s+mint\s*\(", "Mint function found"),
            "owner_only": (r"onlyOwner|require\(msg\.sender\s*==\s*owner", "Owner-only functions"),
            "blacklist": (r"blacklist|isBlacklisted|_blacklist", "Blacklist functionality"),
            "pause": (r"pause|whenNotPaused|_paused", "Pausable contract"),
        }

        for vuln_type, (pattern, description) in patterns.items():
            if re.search(pattern, source_code, re.IGNORECASE):
                severity = "High" if vuln_type in ["reentrancy", "selfdestruct", "delegatecall"] else "Medium"
                vulnerabilities.append({
                    "type": vuln_type,
                    "description": description,
                    "severity": severity
                })

        return vulnerabilities

    def _calculate_contract_score(self, vulnerabilities: list) -> int:
        """Calculate security score based on vulnerabilities."""
        score = 100
        for vuln in vulnerabilities:
            if vuln["severity"] == "High":
                score -= 20
            elif vuln["severity"] == "Medium":
                score -= 10
            else:
                score -= 5
        return max(0, min(100, score))

    def _gemini_analyze_contract(self, source_code: str) -> Optional[Dict]:
        """Analyze contract using Gemini AI."""
        if not self.gemini_api_key:
            return None

        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={self.gemini_api_key}"

            prompt = f"""You are a professional smart contract auditor. Analyze this Solidity code:

{source_code[:8000]}

Identify:
1. Security vulnerabilities (reentrancy, overflow, backdoors, honeypots)
2. Malicious patterns (owner-only minting, hidden fees, blacklists)
3. Code quality issues

Provide:
- Brief summary of findings
- Risk level (Low/Medium/High)
- Security Score (0-100)

End with exactly: "Security Score: XX/100"
"""

            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.3,
                    "maxOutputTokens": 2000
                }
            }

            response = self.session.post(url, json=payload, timeout=30)
            if response.status_code == 200:
                data = response.json()
                text = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")

                # Extract score
                score_match = re.search(r"Security Score:\s*(\d{1,3})/100", text)
                score = int(score_match.group(1)) if score_match else None

                return {
                    "report": text,
                    "score": score
                }
        except Exception as e:
            logger.error(f"Gemini analysis error: {e}")

        return None


# Singleton instance
scanner = CryptoScanner()

"""
Crypto Scanner API Views

Endpoints:
- GET / - Landing page
- GET /api/eth/<address>/ - Scan Ethereum address
- GET /api/btc/<address>/ - Scan Bitcoin address
- GET /api/bsc/<address>/ - Scan BSC address
- GET /api/polygon/<address>/ - Scan Polygon address
- POST /api/scan/ - Universal scan endpoint
- GET /api/contract/<address>/ - Analyze smart contract
- GET /api/market/<coin>/ - Get market data
"""

import json
import hashlib
import logging
from datetime import datetime

from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.cache import cache

from .services import scanner

logger = logging.getLogger(__name__)


def landing(request):
    """Landing page with scanner UI."""
    return render(request, 'scan.html')


@require_http_methods(["GET"])
def scan_eth(request, address: str):
    """
    Scan Ethereum address.

    Returns JSON with:
    - balance, transactions, token_count
    - reputation_score, risk level
    - warnings and analysis
    """
    # Check cache first
    cache_key = f"eth_scan_{hashlib.md5(address.lower().encode()).hexdigest()}"
    cached_result = cache.get(cache_key)

    if cached_result:
        cached_result["cached"] = True
        return JsonResponse(cached_result)

    # Perform scan
    logger.info(f"Scanning ETH address: {address}")
    result = scanner.scan_eth(address)

    # Add metadata
    result["timestamp"] = datetime.now().isoformat()
    result["cached"] = False

    # Cache successful results for 5 minutes
    if result.get("status") == "success":
        cache.set(cache_key, result, timeout=300)

    return JsonResponse(result)


@require_http_methods(["GET"])
def scan_btc(request, address: str):
    """
    Scan Bitcoin address.

    Returns JSON with:
    - balance, transactions, total_received, total_sent
    - reputation_score, risk level
    - warnings and analysis
    """
    # Check cache first
    cache_key = f"btc_scan_{hashlib.md5(address.lower().encode()).hexdigest()}"
    cached_result = cache.get(cache_key)

    if cached_result:
        cached_result["cached"] = True
        return JsonResponse(cached_result)

    # Perform scan
    logger.info(f"Scanning BTC address: {address}")
    result = scanner.scan_btc(address)

    # Add metadata
    result["timestamp"] = datetime.now().isoformat()
    result["cached"] = False

    # Cache successful results for 5 minutes
    if result.get("status") == "success":
        cache.set(cache_key, result, timeout=300)

    return JsonResponse(result)


@csrf_exempt
@require_http_methods(["POST"])
def scan_universal(request):
    """
    Universal scan endpoint.

    POST body:
    {
        "address": "0x...",
        "coin": "ETH" | "BTC" | "auto"
    }

    If coin is "auto", will auto-detect address type.
    """
    try:
        data = json.loads(request.body)
        address = data.get("address", "").strip()
        coin = data.get("coin", "auto").upper()

        if not address:
            return JsonResponse({
                "status": "error",
                "error": "Address is required"
            }, status=400)

        # Auto-detect address type if needed
        if coin == "AUTO":
            detected = scanner.detect_address_type(address)
            if detected:
                coin = detected
            else:
                return JsonResponse({
                    "status": "error",
                    "error": "Could not detect address type. Please specify coin (ETH or BTC)."
                }, status=400)

        # Route to appropriate scanner
        if coin == "ETH":
            return scan_eth(request, address)
        elif coin == "BTC":
            return scan_btc(request, address)
        else:
            return JsonResponse({
                "status": "error",
                "error": f"Unsupported coin: {coin}. Use ETH or BTC."
            }, status=400)

    except json.JSONDecodeError:
        return JsonResponse({
            "status": "error",
            "error": "Invalid JSON payload"
        }, status=400)
    except Exception as e:
        logger.error(f"Scan error: {e}")
        return JsonResponse({
            "status": "error",
            "error": "Internal server error"
        }, status=500)


@require_http_methods(["GET"])
def get_market_data(request, coin: str):
    """
    Get market data for a cryptocurrency.

    Returns:
    - price_usd, price_change_24h
    - market_cap, volume_24h
    - ath (all-time high)
    """
    coin = coin.upper()
    if coin not in ["ETH", "BTC"]:
        return JsonResponse({
            "status": "error",
            "error": f"Unsupported coin: {coin}. Use ETH or BTC."
        }, status=400)

    # Check cache
    cache_key = f"market_{coin}"
    cached_result = cache.get(cache_key)

    if cached_result:
        cached_result["cached"] = True
        return JsonResponse(cached_result)

    result = scanner.get_market_data(coin)
    result["timestamp"] = datetime.now().isoformat()
    result["cached"] = False

    if result.get("status") == "success":
        cache.set(cache_key, result, timeout=60)  # Cache for 1 minute

    return JsonResponse(result)


@require_http_methods(["GET"])
def health_check(request):
    """Health check endpoint for monitoring."""
    return JsonResponse({
        "status": "healthy",
        "service": "Crypto Anti-Scam Scanner",
        "version": "2.0.0",
        "timestamp": datetime.now().isoformat()
    })


# =========================================================================
# MULTI-CHAIN ENDPOINTS (BSC, Polygon)
# =========================================================================

@require_http_methods(["GET"])
def scan_bsc(request, address: str):
    """Scan BSC (Binance Smart Chain) address."""
    cache_key = f"bsc_scan_{hashlib.md5(address.lower().encode()).hexdigest()}"
    cached_result = cache.get(cache_key)

    if cached_result:
        cached_result["cached"] = True
        return JsonResponse(cached_result)

    logger.info(f"Scanning BSC address: {address}")
    result = scanner.scan_chain(address, chain="bsc")

    result["timestamp"] = datetime.now().isoformat()
    result["cached"] = False

    if result.get("status") == "success":
        cache.set(cache_key, result, timeout=300)

    return JsonResponse(result)


@require_http_methods(["GET"])
def scan_polygon(request, address: str):
    """Scan Polygon (MATIC) address."""
    cache_key = f"polygon_scan_{hashlib.md5(address.lower().encode()).hexdigest()}"
    cached_result = cache.get(cache_key)

    if cached_result:
        cached_result["cached"] = True
        return JsonResponse(cached_result)

    logger.info(f"Scanning Polygon address: {address}")
    result = scanner.scan_chain(address, chain="polygon")

    result["timestamp"] = datetime.now().isoformat()
    result["cached"] = False

    if result.get("status") == "success":
        cache.set(cache_key, result, timeout=300)

    return JsonResponse(result)


# =========================================================================
# SMART CONTRACT ANALYSIS
# =========================================================================

@require_http_methods(["GET"])
def analyze_contract(request, address: str):
    """
    Analyze smart contract for security issues.

    Query params:
    - chain: eth (default), bsc, polygon
    """
    chain = request.GET.get("chain", "eth").lower()

    cache_key = f"contract_{chain}_{hashlib.md5(address.lower().encode()).hexdigest()}"
    cached_result = cache.get(cache_key)

    if cached_result:
        cached_result["cached"] = True
        return JsonResponse(cached_result)

    logger.info(f"Analyzing contract on {chain}: {address}")
    result = scanner.analyze_contract(address, chain=chain)

    result["timestamp"] = datetime.now().isoformat()
    result["cached"] = False

    if result.get("status") == "success":
        cache.set(cache_key, result, timeout=600)  # Cache for 10 minutes

    return JsonResponse(result)

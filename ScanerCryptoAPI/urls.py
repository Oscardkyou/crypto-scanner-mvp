from django.urls import path
from . import views

urlpatterns = [
    # Scan endpoints - Multi-chain
    path('eth/<str:address>/', views.scan_eth, name='scan_eth'),
    path('btc/<str:address>/', views.scan_btc, name='scan_btc'),
    path('bsc/<str:address>/', views.scan_bsc, name='scan_bsc'),
    path('polygon/<str:address>/', views.scan_polygon, name='scan_polygon'),
    path('scan/', views.scan_universal, name='scan_universal'),

    # Smart Contract Analysis
    path('contract/<str:address>/', views.analyze_contract, name='analyze_contract'),

    # Market data
    path('market/<str:coin>/', views.get_market_data, name='market_data'),

    # Health check
    path('health/', views.health_check, name='health_check'),
]

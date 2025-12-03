from django.urls import path
from . import views

urlpatterns = [
    # Scan endpoints
    path('eth/<str:address>/', views.scan_eth, name='scan_eth'),
    path('btc/<str:address>/', views.scan_btc, name='scan_btc'),
    path('scan/', views.scan_universal, name='scan_universal'),

    # Market data
    path('market/<str:coin>/', views.get_market_data, name='market_data'),

    # Health check
    path('health/', views.health_check, name='health_check'),
]

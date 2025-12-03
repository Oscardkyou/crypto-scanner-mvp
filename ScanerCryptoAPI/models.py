"""
Crypto Scanner Models

Models for storing:
- Scan history
- Known scam addresses
- User reports
"""

from django.db import models
from django.utils import timezone


class ScanHistory(models.Model):
    """Store scan history for analytics and caching."""

    COIN_CHOICES = [
        ('ETH', 'Ethereum'),
        ('BTC', 'Bitcoin'),
    ]

    RISK_CHOICES = [
        ('Low', 'Low Risk'),
        ('Medium', 'Medium Risk'),
        ('High', 'High Risk'),
        ('Unknown', 'Unknown'),
    ]

    address = models.CharField(max_length=100, db_index=True)
    coin = models.CharField(max_length=10, choices=COIN_CHOICES)

    # Scan results
    balance = models.DecimalField(max_digits=30, decimal_places=18, default=0)
    transactions = models.IntegerField(default=0)
    reputation_score = models.IntegerField(default=50)
    risk_level = models.CharField(max_length=20, choices=RISK_CHOICES, default='Unknown')

    # Metadata
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)

    # Timestamps
    scanned_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Scan History'
        verbose_name_plural = 'Scan Histories'
        ordering = ['-scanned_at']
        indexes = [
            models.Index(fields=['address', 'coin']),
            models.Index(fields=['scanned_at']),
            models.Index(fields=['risk_level']),
        ]

    def __str__(self):
        return f"{self.coin}: {self.address[:20]}... - {self.risk_level}"


class ScamAddress(models.Model):
    """Database of known scam addresses."""

    COIN_CHOICES = [
        ('ETH', 'Ethereum'),
        ('BTC', 'Bitcoin'),
        ('ANY', 'Any'),
    ]

    SCAM_TYPES = [
        ('phishing', 'Phishing'),
        ('ponzi', 'Ponzi Scheme'),
        ('rugpull', 'Rug Pull'),
        ('fake_ico', 'Fake ICO'),
        ('ransomware', 'Ransomware'),
        ('mixer', 'Mixer/Tumbler'),
        ('darknet', 'Darknet Market'),
        ('other', 'Other'),
    ]

    address = models.CharField(max_length=100, unique=True, db_index=True)
    coin = models.CharField(max_length=10, choices=COIN_CHOICES)
    scam_type = models.CharField(max_length=50, choices=SCAM_TYPES, default='other')

    # Details
    name = models.CharField(max_length=200, blank=True, help_text="Name of scam project/entity")
    description = models.TextField(blank=True)
    source = models.CharField(max_length=200, blank=True, help_text="Where this was reported")
    source_url = models.URLField(blank=True)

    # Reports
    report_count = models.IntegerField(default=1)

    # Status
    is_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    # Timestamps
    first_reported = models.DateTimeField(default=timezone.now)
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Scam Address'
        verbose_name_plural = 'Scam Addresses'
        ordering = ['-report_count', '-first_reported']

    def __str__(self):
        return f"[{self.scam_type}] {self.address[:20]}..."


class UserReport(models.Model):
    """User-submitted scam reports."""

    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
        ('duplicate', 'Duplicate'),
    ]

    address = models.CharField(max_length=100, db_index=True)
    coin = models.CharField(max_length=10)
    scam_type = models.CharField(max_length=50, blank=True)

    # Reporter info
    reporter_email = models.EmailField(blank=True)
    reporter_ip = models.GenericIPAddressField(null=True, blank=True)

    # Report details
    description = models.TextField()
    evidence_url = models.URLField(blank=True, help_text="Link to evidence")
    amount_lost = models.DecimalField(max_digits=30, decimal_places=8, null=True, blank=True)

    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_notes = models.TextField(blank=True)

    # Timestamps
    submitted_at = models.DateTimeField(default=timezone.now)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'User Report'
        verbose_name_plural = 'User Reports'
        ordering = ['-submitted_at']

    def __str__(self):
        return f"Report: {self.address[:20]}... ({self.status})"

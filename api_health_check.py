"""
Health check endpoints for monitoring system status
"""

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.db import connection
from django.core.cache import cache
import redis
from datetime import datetime

@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """
    Basic health check endpoint
    Returns 200 if the service is up
    """
    return Response({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'service': 'Yeneta API'
    })

@api_view(['GET'])
@permission_classes([AllowAny])
def readiness_check(request):
    """
    Readiness check - verifies all dependencies are available
    """
    checks = {
        'database': check_database(),
        'cache': check_cache(),
        'redis': check_redis(),
    }
    
    all_healthy = all(checks.values())
    
    return Response({
        'status': 'ready' if all_healthy else 'not_ready',
        'timestamp': datetime.now().isoformat(),
        'checks': checks
    }, status=200 if all_healthy else 503)

def check_database():
    """Check database connectivity"""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return True
    except Exception as e:
        return False

def check_cache():
    """Check cache connectivity"""
    try:
        cache.set('health_check', 'ok', 10)
        return cache.get('health_check') == 'ok'
    except Exception as e:
        return False

def check_redis():
    """Check Redis connectivity"""
    try:
        from django.conf import settings
        r = redis.from_url(settings.CELERY_BROKER_URL)
        return r.ping()
    except Exception as e:
        return False

@api_view(['GET'])
@permission_classes([AllowAny])
def liveness_check(request):
    """
    Liveness check - indicates if the service is alive
    """
    return Response({
        'status': 'alive',
        'timestamp': datetime.now().isoformat()
    })

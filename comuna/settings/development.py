"""
Configurações de DESENVOLVIMENTO.
Uso: DJANGO_SETTINGS_MODULE=comuna.settings.development
"""
from .base import *  # noqa: F401, F403

DEBUG = True

ALLOWED_HOSTS = ['*']

SITE_URL = 'http://127.0.0.1:8000'

# Para debug de emails no console (descomente para usar ao invés do SMTP real):
# EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

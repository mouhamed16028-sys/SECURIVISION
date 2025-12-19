import os
import sys
# Ensure project root is on sys.path so 'backend' package can be imported
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE','backend.settings')
import django
django.setup()
from django.apps import apps
from django.template.loader import get_template
from django.template import engines

print('INSTALLED_APPS:', list(apps.app_configs.keys()))
if 'dashboard' in apps.app_configs:
    app = apps.get_app_config('dashboard')
    print('dashboard.path=', app.path)
    print('dashboard.module=', app.module)

eng = engines['django']
print('TEMPLATE DIRS =', eng.dirs)
print('APP_DIRS =', eng.app_dirs)
try:
    loaders = eng.engine.loaders
except Exception:
    loaders = None
print('LOADERS =', loaders)

for t in ['dashboard/home.html','dashboard/cameras.html','dashboard/incidents.html']:
    try:
        tmpl = get_template(t)
        print('FOUND:', t, '->', tmpl)
    except Exception as e:
        print('MISSING:', t, type(e).__name__, str(e))

import importlib
import backend.settings as s
print('settings module file (imported) =', getattr(s, '__file__', None))
print('settings.INSTALLED_APPS =', getattr(s, 'INSTALLED_APPS', None))

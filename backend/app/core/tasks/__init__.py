import importlib
from pathlib import Path

# Celery's autodiscover_tasks only imports this package's __init__.py — it
# does not know to look inside for individual modules (email.py, and
# later statement.py, image_upload.py, ml.py). Each module registers its
# own @celery_app.task only when actually imported, so we import every
# sibling .py file here, the same "walk and import" idea as
# core/model_registry.py. New task files need no registration anywhere else.
_package_dir = Path(__file__).parent

for _file in _package_dir.glob("*.py"):
    if _file.stem == "__init__":
        continue
    importlib.import_module(f"{__name__}.{_file.stem}")

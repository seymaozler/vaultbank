import importlib
import os

MODELS_FILENAME = "models.py"

# Root package that contains every domain module (auth, bank_account, ...).
# We walk the filesystem starting here instead of the repo root so we don't
# accidentally pick up test fixtures or scripts named "models.py".
APP_ROOT = os.path.join("backend", "app")


def discover_and_import_models() -> list[str]:
    """
    Walk the app package, find every `models.py` file, and import it.

    SQLModel only registers a table in `SQLModel.metadata` when the class
    body actually runs — i.e. when the module is imported. Alembic's
    autogenerate reads that metadata, so any model module we forget to
    import silently disappears from migrations. This function removes the
    need to remember: add a new domain folder with a `models.py`, and it is
    picked up automatically.
    """
    imported_modules: list[str] = []

    for current_dir, _dirs, files in os.walk(APP_ROOT):
        if MODELS_FILENAME not in files:
            continue

        file_path = os.path.join(current_dir, MODELS_FILENAME)
        module_name = _path_to_module_name(file_path)

        importlib.import_module(module_name)
        imported_modules.append(module_name)

    return imported_modules


def _path_to_module_name(file_path: str) -> str:
    without_extension = file_path[: -len(".py")]
    return without_extension.replace(os.sep, ".")
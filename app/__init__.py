"""Shim de compatibilidade retroativa para imports legados `app.*`.

Redireciona módulos `app.*` para os pacotes canônicos do Monorepo:
- `app.main` -> `whatsapp_bot.main`
- `app.integrations.*` -> `whatsapp_bot.integrations.*`
- `app.api.webhook.*` -> `whatsapp_bot.api.webhook.*`
- `app.core.*`, `app.agent.*`, `app.db.*`, `app.modules.*`, `app.api.v1*`, `app.api.ws*` -> `c3po_core.*`
"""
from __future__ import annotations

import importlib
import importlib.abc
import importlib.machinery
from pathlib import Path
import sys
from types import ModuleType

_REPO_ROOT = Path(__file__).resolve().parent.parent
for _pkg_root in (
    str(_REPO_ROOT / "packages" / "core"),
    str(_REPO_ROOT / "apps" / "whatsapp-bot"),
):
    if _pkg_root not in sys.path:
        sys.path.insert(0, _pkg_root)


def _resolve_target_name(fullname: str) -> str | None:
    if fullname == "app.main":
        return "whatsapp_bot.main"
    if fullname == "app.integrations" or fullname.startswith("app.integrations."):
        return "whatsapp_bot." + fullname[len("app.") :]
    if fullname == "app.api.webhook" or fullname.startswith("app.api.webhook."):
        return "whatsapp_bot." + fullname[len("app.") :]
    if fullname.startswith("app.") and fullname != "app.api":
        return "c3po_core." + fullname[len("app.") :]
    return None


class _AppCompatLoader(importlib.abc.Loader):
    """Loader que retorna exatamente a instância do módulo alvo canônico."""

    def __init__(self, target_name: str, target_module: ModuleType) -> None:
        self._target_name = target_name
        self._target_module = target_module
        self._saved: tuple[str, str | None, object] | None = None

    def create_module(self, spec: importlib.machinery.ModuleSpec) -> ModuleType:
        self._saved = (
            self._target_module.__name__,
            getattr(self._target_module, "__package__", None),
            getattr(self._target_module, "__spec__", None),
        )
        return self._target_module

    def exec_module(self, module: ModuleType) -> None:
        if self._saved is not None:
            orig_name, orig_package, orig_spec = self._saved
            module.__name__ = orig_name
            module.__package__ = orig_package
            if orig_spec is not None:
                module.__spec__ = orig_spec  # type: ignore[assignment]

    def is_package(self, fullname: str) -> bool:
        return hasattr(self._target_module, "__path__")

    def get_code(self, fullname: str):
        loader = getattr(self._target_module, "__loader__", None)
        if loader is not None and hasattr(loader, "get_code"):
            return loader.get_code(self._target_name)
        spec = getattr(self._target_module, "__spec__", None)
        if spec is not None and spec.origin and spec.origin.endswith(".py"):
            source = Path(spec.origin).read_text(encoding="utf-8")
            return compile(source, spec.origin, "exec")
        return None


class _AppCompatFinder(importlib.abc.MetaPathFinder):
    """Finder que mapeia `app.*` para `c3po_core.*` ou `whatsapp_bot.*`."""

    def find_spec(
        self,
        fullname: str,
        path: object = None,
        target: ModuleType | None = None,
    ) -> importlib.machinery.ModuleSpec | None:
        target_name = _resolve_target_name(fullname)
        if target_name is None:
            return None

        try:
            target_module = importlib.import_module(target_name)
        except ModuleNotFoundError as exc:
            # Propaga somente se a falha veio de dentro do módulo alvo existente,
            # retornando None se o próprio `target_name` não existir.
            if exc.name == target_name or target_name.startswith(f"{exc.name}."):
                return None
            raise

        is_pkg = hasattr(target_module, "__path__")
        spec = importlib.machinery.ModuleSpec(
            name=fullname,
            loader=_AppCompatLoader(target_name, target_module),
            is_package=is_pkg,
        )
        if is_pkg:
            spec.submodule_search_locations = list(target_module.__path__)
        return spec


if not any(isinstance(finder, _AppCompatFinder) for finder in sys.meta_path):
    sys.meta_path.insert(0, _AppCompatFinder())

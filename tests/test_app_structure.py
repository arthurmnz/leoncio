import importlib


def test_app_modules_importable():
    """Valida que todos os módulos principais do Monorepo (c3po_core e whatsapp_bot) podem ser importados sem erro."""
    modules = [
        "c3po_core",
        "c3po_core.core.memory",
        "c3po_core.core.crypto",
        "c3po_core.db",
        "c3po_core.db.models",
        "c3po_core.db.session",
        "c3po_core.db.seed",
        "c3po_core.db.repositories.user_repo",
        "c3po_core.agent.memory",
        "c3po_core.modules.scheduler",
        "c3po_core.modules.scheduler.config",
        "c3po_core.modules.scheduler.service",
        "c3po_core.modules.scheduler.runner",
        "c3po_core.modules.devices_control",
        "c3po_core.modules.devices_control.config",
        "c3po_core.modules.devices_control.service",
        "c3po_core.modules.jobs_career",
        "c3po_core.api.v1",
        "c3po_core.api.ws",
        "whatsapp_bot",
        "whatsapp_bot.main",
        "whatsapp_bot.api.webhook",
        "whatsapp_bot.integrations.evolution",
        "whatsapp_bot.integrations.evolution.client",
    ]
    for mod_name in modules:
        mod = importlib.import_module(mod_name)
        assert mod is not None


def test_legacy_app_compatibility_shim():
    """Valida que imports legados `app.*` apontam para os mesmos objetos dos pacotes canônicos."""
    import app.api.webhook as legacy_webhook
    import app.core.crypto as legacy_crypto
    import app.db.session as legacy_session
    import app.integrations.evolution as legacy_evolution
    import app.main as legacy_main
    import app.modules.scheduler as legacy_scheduler
    import c3po_core.core.crypto as core_crypto
    import c3po_core.db.session as core_session
    import c3po_core.modules.scheduler as core_scheduler
    import whatsapp_bot.api.webhook as bot_webhook
    import whatsapp_bot.integrations.evolution as bot_evolution
    import whatsapp_bot.main as bot_main

    assert legacy_main.app is bot_main.app
    assert legacy_webhook is bot_webhook
    assert legacy_evolution is bot_evolution
    assert legacy_crypto is core_crypto
    assert legacy_session.get_db is core_session.get_db
    assert legacy_scheduler is core_scheduler


def test_webhook_route_registered_in_main_app():
    """Valida que as rotas POST /webhook e GET /v1/health estão registradas em whatsapp_bot.main:app."""
    from whatsapp_bot.api.webhook import router as webhook_router
    from whatsapp_bot.main import app

    router_routes = [
        (route.path, tuple(sorted(route.methods)))
        for route in webhook_router.routes
        if hasattr(route, "path") and hasattr(route, "methods")
    ]
    assert any(path == "/webhook" and "POST" in methods for path, methods in router_routes)

    openapi_paths = app.openapi().get("paths", {})
    assert "/webhook" in openapi_paths
    assert "post" in openapi_paths["/webhook"]
    assert "/v1/health" in openapi_paths
    assert "get" in openapi_paths["/v1/health"]

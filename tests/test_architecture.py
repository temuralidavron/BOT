"""Qatlam qoidalarini qulflaydi — prezentatsiyadagi va'da kod bilan tasdiqlansin."""
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def sources(*parts: str) -> list[pathlib.Path]:
    return sorted((ROOT.joinpath(*parts)).rglob("*.py"))


def offenders(files, pattern: str) -> list[str]:
    rx = re.compile(pattern)
    hits = []
    for path in files:
        for lineno, line in enumerate(path.read_text().splitlines(), 1):
            if rx.search(line):
                hits.append(f"{path.relative_to(ROOT)}:{lineno}: {line.strip()}")
    return hits


def test_services_do_not_know_about_telegram():
    assert not offenders(sources("bot", "services"), r"\bimport aiogram|from aiogram\b")


def test_services_do_not_import_handlers():
    assert not offenders(sources("bot", "services"), r"bot\.handlers")


def test_handlers_do_not_touch_the_orm_directly():
    assert not offenders(sources("bot", "handlers"), r"\.objects\.|sync_to_async")


def test_handlers_do_not_build_keyboards_inline():
    assert not offenders(sources("bot", "handlers"), r"(Reply|Inline)KeyboardBuilder")


def test_keyboards_never_query_the_database():
    assert not offenders(sources("bot", "keyboards"), r"\.objects\.|sync_to_async")


def test_models_depend_on_nothing_from_the_bot():
    assert not offenders([ROOT / "core" / "models.py"], r"^\s*(from|import)\s+(bot|aiogram)\b")


# Ko'rinish qatlami (matn shabloni yig'adigan joylar) — literal ruxsat etiladi.
VIEW_LAYER = {"bot/utils/format.py", "bot/utils/render.py", "bot/keyboards/inline.py"}

LONG_LITERAL = re.compile(r"[\"']([^\"'\n]{25,})[\"']")
TECHNICAL = re.compile(r"https?://|^[A-Za-z0-9_\-./:%{}\[\]() ,=]+$")


@pytest.mark.parametrize("folder", ["handlers", "keyboards", "middlewares", "filters", "utils"])
def test_user_facing_text_lives_in_texts_py(folder):
    """Foydalanuvchiga ko'rinadigan matn faqat bot/texts.py da bo'lsin."""
    hits = []
    for path in sources("bot", folder):
        rel = str(path.relative_to(ROOT))
        if rel in VIEW_LAYER:
            continue
        for lineno, line in enumerate(path.read_text().splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("#") or '"""' in line:
                continue
            for match in LONG_LITERAL.finditer(line):
                value = match.group(1)
                if TECHNICAL.search(value):
                    continue
                hits.append(f"{rel}:{lineno}: {value[:60]}")
    assert not hits, "Bu matnlar bot/texts.py ga ko'chirilsin:\n" + "\n".join(hits)


def test_every_router_is_registered(dp):
    registered = {r.name for r in dp.sub_routers}

    declared = set()
    for path in sources("bot", "handlers"):
        for match in re.finditer(r'Router\(name="([^"]+)"\)', path.read_text()):
            declared.add(match.group(1))

    assert declared == registered, f"Ro'yxatdan o'tmagan router: {declared - registered}"


def test_admin_and_courier_routers_come_before_client_routers(dp):
    order = [r.name for r in dp.sub_routers]

    assert order.index("errors") == 0, "errors router eng birinchi bo'lishi kerak"
    assert order.index("common") < order.index("admin")
    first_client = min(i for i, name in enumerate(order) if name.startswith("client"))
    assert order.index("admin") < first_client
    assert order.index("courier") < first_client
    assert order[-1] == "client-menu", "fallback handler eng oxirida turishi kerak"

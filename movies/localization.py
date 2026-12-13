"""Shared Arabic UI and catalog text; English database records stay editable."""

import html
import json
import re
import unicodedata
from pathlib import Path

from django.db.models import Q
from django.utils.translation import get_language

ROOT = Path(__file__).resolve().parent / "translations"


def load_catalog(filename):
    return json.loads((ROOT / filename).read_text(encoding="utf-8"))


UI = load_catalog("ar.json")
CONTENT = load_catalog("catalog_ar.json")


def is_arabic():
    return (get_language() or "en").startswith("ar")


def text(message, **values):
    source = str(message)
    key = " ".join(html.unescape(source).split())
    translated = UI.get(key, source) if is_arabic() else source
    return translated.format(**values) if values else translated


def movie_text(movie, field):
    original = getattr(movie, field)
    if not is_arabic():
        return original
    return CONTENT["movies"].get(movie.title, {}).get(field, original)


def actor_text(actor, field):
    original = getattr(actor, field)
    if not is_arabic():
        return original
    return CONTENT["actors"].get(actor.name, {}).get(field, original)


def normalize_search(value):
    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", value)
    return value.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي"})).strip()


def name_query(query, kind):
    """Match Arabic aliases in either language, as well as English database names."""
    field = "title" if kind == "movies" else "name"
    needle = normalize_search(query)
    aliases = [original for original, entry in CONTENT[kind].items()
               if needle and needle in normalize_search(entry.get(field, ""))]
    return Q(**{f"{field}__icontains": query}) | Q(**{f"{field}__in": aliases})


def context(request):
    from accounts.permissions import can_moderate_reviews, has_catalog_permission, is_movie_admin
    arabic = is_arabic()
    return {"is_arabic": arabic, "site_language": "ar" if arabic else "en",
            "ui_messages": UI if arabic else {},
            "can_manage_movies": is_movie_admin(request.user),
            "can_moderate_reviews": can_moderate_reviews(request.user),
            "is_editor": request.user.is_authenticated and request.user.groups.filter(name="Editors").exists(),
            **{f"can_{action}_{model}s": has_catalog_permission(request.user, f"{app}.{action}_{model}")
               for app, model in (("movies", "movie"), ("actors", "actor"))
               for action in ("add", "change", "delete")}}


def localize_form(form):
    """Translate labels without changing database fields or submitted choice values."""
    for name, field in form.fields.items():
        field.label = text(field.label or name.replace("_", " ").capitalize())
        if field.help_text:
            field.help_text = text(field.help_text)
        if "placeholder" in field.widget.attrs:
            field.widget.attrs["placeholder"] = text(field.widget.attrs["placeholder"])
        if name == "category":
            field.choices = [(value, text(label)) for value, label in field.choices]

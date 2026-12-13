from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Avg
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ActorForm
from .models import Actor
from movies.localization import name_query, text
from accounts.permissions import catalog_permission_required


def actor_list(request):
    query = request.GET.get("q", "").strip()
    actors = Actor.objects.filter(name_query(query, "actors")).order_by("name", "pk")
    page = Paginator(actors, 10).get_page(request.GET.get("page"))
    filters = request.GET.copy()
    filters.pop("page", None)
    return render(
        request,
        "actors/list.html",
        {
            "actors": page,
            "q": query,
            "page_obj": page,
            "pagination_query": filters.urlencode(),
        },
    )


def actor_detail(request, pk):
    actor = get_object_or_404(Actor, pk=pk)
    return render(
        request,
        "actors/detail.html",
        {
            "actor": actor,
            "movies": actor.movies.annotate(average_score=Avg("reviews__score")),
        },
    )


@catalog_permission_required("actors", "actor")
def actor_form(request, pk=None):
    """Create or edit an actor, including an optional replacement avatar."""
    actor = get_object_or_404(Actor, pk=pk) if pk else None
    form = ActorForm(
        request.POST if request.method == "POST" else None,
        request.FILES or None,
        instance=actor,
    )
    if request.method == "POST" and form.is_valid():
        created = actor is None
        actor = form.save()
        messages.success(
            request,
            text("Actor added successfully." if created else "Actor updated successfully."),
        )
        return redirect("actor_detail", pk=actor.pk)
    return render(request, "form.html", {"form": form, "item": actor, "kind": "Actor"})


@catalog_permission_required("actors", "actor", "delete")
def actor_delete(request, pk):
    actor = get_object_or_404(Actor, pk=pk)
    if request.method == "POST":
        actor.delete()
        messages.success(request, text("Actor deleted."))
        return redirect("actor_list")
    return render(
        request,
        "delete.html",
        {"item": actor, "kind": "actor", "cancel_url": "actor_detail"},
    )

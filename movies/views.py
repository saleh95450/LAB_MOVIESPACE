from django.contrib import messages
from django.contrib.auth.decorators import login_required
import json
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from django.views.decorators.cache import never_cache

from actors.models import Actor
from accounts.permissions import can_moderate_reviews, catalog_permission_required, movie_admin_required
from django.core.exceptions import PermissionDenied
from django.contrib.auth.views import redirect_to_login

from .forms import GalleryForm, MovieForm, ReviewForm
from .models import Bookmark, Movie, MovieImage, Review
from .localization import name_query, text
from .ordering import SORT_FIELDS, SORT_OPTIONS
from .presentation import build_editor_picks, build_spotlight_slides
from .trailers import TRAILERS


def home(request):
    """Show audience favorites, the busiest actors, and the newest reviews."""
    movies = list(
        Movie.objects.annotate(average_score=Avg("reviews__score"))
        .prefetch_related("gallery")
        .order_by("-average_score", "-release_year")
    )
    actors = Actor.objects.annotate(movie_count=Count("movies")).order_by(
        "-movie_count", "name"
    )[:8]
    latest_reviews = Review.objects.select_related("movie", "user")[:3]
    context = {
        "movies": movies[:12],
        "slides": build_spotlight_slides(movies),
        "editor_picks": build_editor_picks(movies),
        "actors": actors,
        "reviews": latest_reviews,
    }
    return render(request, "home.html", context)


@require_GET
def top_movies(request):
    """Rank the local collection by IMDb score, breaking ties by vote count."""
    movies = Movie.objects.filter(imdb_rating__isnull=False).order_by(
        "-imdb_rating", "-imdb_votes", "title", "pk"
    )[:10]
    return render(request, "movies/top.html", {"movies": movies})


@require_GET
def movie_preview(request, pk):
    movie = get_object_or_404(Movie, pk=pk)
    backdrop = movie.gallery.first()
    trailer, _ = TRAILERS.get(movie.title, ("", 0))
    return JsonResponse({
        "id": str(movie.pk), "title": movie.display_title,
        "original_title": movie.title,
        "description": movie.display_description, "year": movie.release_year,
        "category": text(movie.category), "age": movie.age_rating,
        "runtime": movie.runtime_display,
        "rating": str(movie.imdb_rating) if movie.imdb_rating else "",
        "poster": movie.featured_image.url if movie.featured_image else "",
        "backdrop": backdrop.image.url if backdrop else "",
        "trailer": f"https://www.youtube.com/watch?v={trailer}" if trailer else "",
        "url": reverse("movie_detail", args=[movie.pk]),
    })


@require_GET
def watchlist(request):
    """Use account bookmarks for members and browser storage for guests."""
    movies = Movie.objects.annotate(average_score=Avg("reviews__score"))
    if request.user.is_authenticated:
        movies = movies.filter(bookmarks__user=request.user)
    return render(request, "movies/watchlist.html", {"movies": movies})


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def bookmarks(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            movie_id = data.get("movie_id")
            desired = data.get("saved")
            if type(movie_id) is not int or type(desired) is not bool:
                raise ValueError
        except (ValueError, TypeError, AttributeError, UnicodeDecodeError):
            return JsonResponse({"error": "Invalid bookmark request."}, status=400)
        movie = get_object_or_404(Movie, pk=movie_id)
        with transaction.atomic():
            if desired:
                Bookmark.objects.get_or_create(user=request.user, movie=movie)
            else:
                Bookmark.objects.filter(user=request.user, movie=movie).delete()
    ids = Bookmark.objects.filter(user=request.user).values_list("movie_id", flat=True)
    return JsonResponse({"saved": [str(pk) for pk in ids]})


def movie_list(request):
    movies = Movie.objects.annotate(average_score=Avg("reviews__score"))
    query = request.GET.get("q", "").strip()
    selected_categories = list(
        dict.fromkeys(value for value in request.GET.getlist("category") if value)
    )
    age_rating = request.GET.get("age_rating", "")
    sort = request.GET.get("sort", "newest")
    if sort not in SORT_FIELDS:
        sort = "newest"
    if query:
        movies = movies.filter(name_query(query, "movies"))
    if selected_categories:
        movies = movies.filter(category__in=selected_categories)
    if age_rating:
        movies = movies.filter(age_rating=age_rating)
    movies = movies.order_by(*SORT_FIELDS[sort])
    page = Paginator(movies, 10).get_page(request.GET.get("page"))
    filters = request.GET.copy()
    filters.pop("page", None)
    return render(
        request,
        "movies/list.html",
        {
            "movies": page,
            "page_obj": page,
            "pagination_query": filters.urlencode(),
            "q": query,
            "selected_categories": selected_categories,
            "rating": age_rating,
            "categories": Movie.CATEGORIES,
            "ratings": Movie.AGE_RATINGS,
            "sort": sort,
            "sort_options": SORT_OPTIONS,
        },
    )


def search(request):
    """Search movie titles and actor names with the same case-insensitive query."""
    query = request.GET.get("q", "").strip()
    movies = Movie.objects.none()
    actors = Actor.objects.none()
    if query:
        movies = Movie.objects.filter(name_query(query, "movies")).annotate(
            average_score=Avg("reviews__score")
        )
        actors = Actor.objects.filter(name_query(query, "actors"))
    return render(
        request, "search.html", {"q": query, "movies": movies, "actors": actors}
    )


@require_GET
def search_suggestions(request):
    """Return a small suggestion list from the first non-whitespace character."""
    query = request.GET.get("q", "").strip()[:120]
    if not query:
        return JsonResponse({"results": []})

    results = []
    for movie in Movie.objects.filter(name_query(query, "movies"))[:6]:
        results.append({
            "title": movie.display_title,
            "original_title": movie.title,
            "type": "Movie",
            "year": movie.release_year,
            "category": text(movie.category),
            "runtime": movie.runtime_display,
            "rating": str(movie.imdb_rating) if movie.imdb_rating else None,
            "url": reverse("movie_detail", args=[movie.pk]),
            "image": movie.featured_image.url if movie.featured_image else None,
        })
    for actor in Actor.objects.filter(name_query(query, "actors")).annotate(movie_count=Count("movies"))[:4]:
        results.append({
            "title": actor.display_name,
            "original_title": actor.name,
            "type": "Actor",
            "movie_count": actor.movie_count,
            "url": reverse("actor_detail", args=[actor.pk]),
            "image": actor.avatar.url if actor.avatar else None,
        })
    return JsonResponse({"results": results})


def movie_detail(request, pk):
    movie = get_object_or_404(
        Movie.objects.annotate(average_score=Avg("reviews__score")).prefetch_related("reviews__user", "cast", "gallery"), pk=pk
    )
    if request.method == "POST" and not request.user.is_authenticated:
        return redirect_to_login(reverse("movie_detail", args=[pk]) + "#write-review")
    form = ReviewForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        review = form.save(commit=False)
        review.movie = movie
        review.user = request.user
        review.save()
        messages.success(request, text("Your review is now part of the conversation."))
        return redirect("movie_detail", pk=pk)
    similar_movies = (
        Movie.objects.filter(category=movie.category)
        .exclude(pk=movie.pk)
        .annotate(average_score=Avg("reviews__score"))
        .order_by(*SORT_FIELDS["imdb"])[:6]
    )
    return render(
        request,
        "movies/detail.html",
        {
            "movie": movie,
            "form": form,
            "similar_movies": similar_movies,
            "backdrop": movie.gallery.first(),
            "trailer_url": f"https://www.youtube.com/watch?v={TRAILERS[movie.title][0]}" if movie.title in TRAILERS else "",
        },
    )


@catalog_permission_required("movies", "movie")
def movie_form(request, pk=None):
    """Use the same validated form to add a movie or update an existing one."""
    movie = get_object_or_404(Movie, pk=pk) if pk else None
    form = MovieForm(
        request.POST if request.method == "POST" else None,
        request.FILES or None,
        instance=movie,
    )
    if request.method == "POST" and form.is_valid():
        created = movie is None
        # The movie and its many-to-many cast must succeed or roll back together.
        with transaction.atomic():
            movie = form.save()
        messages.success(
            request,
            text("Movie added successfully." if created else "Movie updated successfully."),
        )
        return redirect("movie_edit", pk=movie.pk)
    return render(
        request,
        "form.html",
        {
            "form": form,
            "item": movie,
            "kind": "Movie",
            "gallery_form": GalleryForm() if movie else None,
        },
    )


@require_POST
@login_required
def review_delete(request, pk, review_pk):
    if not can_moderate_reviews(request.user):
        raise PermissionDenied
    review = get_object_or_404(Review, pk=review_pk, movie_id=pk)
    review.delete()
    messages.success(request, text("Review deleted successfully."))
    return redirect(reverse("movie_detail", args=[pk]) + "#reviews")


@catalog_permission_required("movies", "movie", "delete")
def movie_delete(request, pk):
    movie = get_object_or_404(Movie, pk=pk)
    if request.method == "POST":
        movie.delete()
        messages.success(request, text("Movie deleted."))
        return redirect("movie_list")
    return render(
        request,
        "delete.html",
        {"item": movie, "kind": "movie", "cancel_url": "movie_detail"},
    )


@require_POST
@movie_admin_required
def gallery_add(request, pk):
    """Add one gallery image to the selected movie after upload validation."""
    movie = get_object_or_404(Movie, pk=pk)
    form = GalleryForm(request.POST, request.FILES)
    if form.is_valid():
        picture = form.save(commit=False)
        picture.movie = movie
        picture.save()
        messages.success(request, text("Gallery image added. You can add another below."))
        return redirect("movie_edit", pk=pk)
    return render(
        request,
        "form.html",
        {
            "form": MovieForm(instance=movie),
            "item": movie,
            "kind": "Movie",
            "gallery_form": form,
        },
        status=400,
    )


@require_POST
@movie_admin_required
def gallery_delete(request, pk, image_pk):
    with transaction.atomic():
        picture = get_object_or_404(MovieImage, pk=image_pk, movie_id=pk)
        storage, name = picture.image.storage, picture.image.name
        picture.delete()
        # File storage cannot roll back: remove the file only after the DB commits.
        if name:
            transaction.on_commit(lambda: storage.delete(name))
    messages.success(request, text("Gallery image removed."))
    return redirect("movie_edit", pk=pk)

from django.conf import settings
from django.conf.urls.static import static
from django.conf.urls.i18n import set_language
from django.urls import path
from django.contrib import admin
from accounts import views as account_views

from actors import views as actor_views
from movies import views as movie_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/register/", account_views.register, name="register"),
    path("accounts/login/", account_views.sign_in, name="login"),
    path("accounts/logout/", account_views.sign_out, name="logout"),
    path("accounts/profile/", account_views.profile, name="profile"),
    path("accounts/bookmarks/", movie_views.bookmarks, name="bookmarks"),
    path("language/", set_language, name="set_language"),
    path("", movie_views.home, name="home"),
    path("search/", movie_views.search, name="search"),
    path("search/suggestions/", movie_views.search_suggestions, name="search_suggestions"),
    path("movies/", movie_views.movie_list, name="movie_list"),
    path("watchlist/", movie_views.watchlist, name="watchlist"),
    path("top-10/", movie_views.top_movies, name="top_movies"),
    path("movies/add/", movie_views.movie_form, name="movie_add"),
    path("movies/<int:pk>/", movie_views.movie_detail, name="movie_detail"),
    path("movies/<int:pk>/preview/", movie_views.movie_preview, name="movie_preview"),
    path("movies/<int:pk>/reviews/<int:review_pk>/delete/", movie_views.review_delete, name="review_delete"),
    path("movies/<int:pk>/edit/", movie_views.movie_form, name="movie_edit"),
    path("movies/<int:pk>/delete/", movie_views.movie_delete, name="movie_delete"),
    path("movies/<int:pk>/gallery/add/", movie_views.gallery_add, name="gallery_add"),
    path(
        "movies/<int:pk>/gallery/<int:image_pk>/delete/",
        movie_views.gallery_delete,
        name="gallery_delete",
    ),
    path("actors/", actor_views.actor_list, name="actor_list"),
    path("actors/add/", actor_views.actor_form, name="actor_add"),
    path("actors/<int:pk>/", actor_views.actor_detail, name="actor_detail"),
    path("actors/<int:pk>/edit/", actor_views.actor_form, name="actor_edit"),
    path("actors/<int:pk>/delete/", actor_views.actor_delete, name="actor_delete"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import TestCase, override_settings
from django.urls import reverse

from actors.models import Actor
from movies.models import Movie, MovieImage, Review
from movies.tests import upload


class CatalogRoleTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        media = override_settings(MEDIA_ROOT=directory.name)
        media.enable()
        self.addCleanup(media.disable)
        self.editor = get_user_model().objects.create_user("editor")
        self.editor.groups.add(Group.objects.get(name="Editors"))
        self.moderator = get_user_model().objects.create_user("moderator")
        self.moderator.groups.add(Group.objects.get(name="Moderators"))
        self.movie = Movie.objects.create(title="Original", description="Story", release_year=2025,
                                          category="Drama", age_rating="PG", featured_image="movies/test.jpg")
        self.actor = Actor.objects.create(name="Actor", bio="Biography", avatar="actors/test.jpg")
        self.review = Review.objects.create(movie=self.movie, user=self.moderator, score=4, text="A review")
        self.client.force_login(self.editor)

    def test_groups_have_exact_requested_permissions(self):
        expected = {f"{app}.{action}_{model}" for app, model in (("movies", "movie"), ("actors", "actor"))
                    for action in ("view", "add", "change", "delete")}
        self.assertEqual(self.editor.get_group_permissions(), expected)
        self.assertEqual(self.moderator.get_group_permissions(), {"movies.delete_review"})
        self.assertFalse(self.editor.is_staff)
        self.assertFalse(self.editor.has_perm("movies.change_review"))
        self.assertFalse(self.moderator.has_perm("movies.change_review"))

    def test_editor_can_create_update_read_and_delete_films(self):
        data = {"title": "Added film", "description": "Story", "release_year": 2026,
                "category": "Action", "age_rating": "PG", "cast": [self.actor.pk], "featured_image": upload()}
        self.assertEqual(self.client.get(reverse("movie_add")).status_code, 200)
        self.assertEqual(self.client.post(reverse("movie_add"), data).status_code, 302)
        movie = Movie.objects.get(title="Added film")
        self.assertEqual(list(movie.cast.all()), [self.actor])
        self.assertEqual(self.client.get(reverse("movie_detail", args=[movie.pk])).status_code, 200)
        data.pop("featured_image")
        data["title"] = "Edited film"
        self.assertEqual(self.client.post(reverse("movie_edit", args=[movie.pk]), data).status_code, 302)
        movie.refresh_from_db()
        self.assertEqual(movie.title, "Edited film")
        self.assertEqual(self.client.post(reverse("movie_delete", args=[movie.pk])).status_code, 302)
        self.assertFalse(Movie.objects.filter(pk=movie.pk).exists())

    def test_editor_can_create_update_read_and_delete_actors(self):
        data = {"name": "New actor", "bio": "Biography", "avatar": upload()}
        self.assertEqual(self.client.post(reverse("actor_add"), data).status_code, 302)
        actor = Actor.objects.get(name="New actor")
        self.assertEqual(self.client.get(reverse("actor_detail", args=[actor.pk])).status_code, 200)
        self.assertEqual(self.client.post(reverse("actor_edit", args=[actor.pk]), {"name": "Edited actor", "bio": "Updated"}).status_code, 302)
        actor.refresh_from_db()
        self.assertEqual(actor.name, "Edited actor")
        self.assertEqual(self.client.post(reverse("actor_delete", args=[actor.pk])).status_code, 302)
        self.assertFalse(Actor.objects.filter(pk=actor.pk).exists())

    def test_editor_cannot_delete_reviews_manage_gallery_or_enter_admin(self):
        picture = MovieImage.objects.create(movie=self.movie, image="gallery/test.jpg")
        for name, args in (("review_delete", [self.movie.pk, self.review.pk]),
                           ("gallery_add", [self.movie.pk]), ("gallery_delete", [self.movie.pk, picture.pk])):
            self.assertEqual(self.client.post(reverse(name, args=args)).status_code, 403)
        self.assertTrue(Review.objects.filter(pk=self.review.pk).exists())
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)
        response = self.client.get(reverse("movie_edit", args=[self.movie.pk]))
        self.assertNotContains(response, reverse("gallery_add", args=[self.movie.pk]))

    def test_moderator_cannot_manage_actors_or_films(self):
        self.client.force_login(self.moderator)
        for name, args in (("movie_add", []), ("movie_edit", [self.movie.pk]), ("movie_delete", [self.movie.pk]),
                           ("actor_add", []), ("actor_edit", [self.actor.pk]), ("actor_delete", [self.actor.pk])):
            for method in (self.client.get, self.client.post):
                self.assertEqual(method(reverse(name, args=args)).status_code, 403)

    def test_individual_permissions_are_checked_per_action_and_in_ui(self):
        user = get_user_model().objects.create_user("add_only")
        user.user_permissions.add(Permission.objects.get(content_type__app_label="movies", codename="add_movie"))
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("movie_add")).status_code, 200)
        for name in ("movie_edit", "movie_delete"):
            self.assertEqual(self.client.post(reverse(name, args=[self.movie.pk])).status_code, 403)
        self.assertContains(self.client.get(reverse("movie_list")), reverse("movie_add"))
        detail = self.client.get(reverse("movie_detail", args=[self.movie.pk]))
        self.assertNotContains(detail, reverse("movie_edit", args=[self.movie.pk]))
        self.assertNotContains(detail, reverse("movie_delete", args=[self.movie.pk]))

    def test_editor_links_and_badge(self):
        self.assertContains(self.client.get(reverse("movie_list")), reverse("movie_add"))
        self.assertContains(self.client.get(reverse("actor_list")), reverse("actor_add"))
        self.assertContains(self.client.get(reverse("movie_detail", args=[self.movie.pk])), reverse("movie_edit", args=[self.movie.pk]))
        self.assertContains(self.client.get(reverse("actor_detail", args=[self.actor.pk])), reverse("actor_delete", args=[self.actor.pk]))
        self.assertContains(self.client.get(reverse("profile")), "Editor")

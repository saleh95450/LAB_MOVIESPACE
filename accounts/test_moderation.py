from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import Client, TestCase
from django.urls import reverse

from movies.models import Movie, Review


class ReviewModerationTests(TestCase):
    def setUp(self):
        self.moderator = get_user_model().objects.create_user("moderator")
        group, _ = Group.objects.get_or_create(name="Moderators")
        group.permissions.add(Permission.objects.get(content_type__app_label="movies", codename="delete_review"))
        self.moderator.groups.add(group)
        self.member = get_user_model().objects.create_user("member")
        self.movie = Movie.objects.create(title="Film", description="Story", release_year=2025,
                                          category="Drama", age_rating="PG", featured_image="movies/test.jpg")
        self.review = Review.objects.create(movie=self.movie, user=self.member, text="A review", score=1)
        Review.objects.create(movie=self.movie, user=self.member, text="Another review", score=5)
        self.url = reverse("review_delete", args=[self.movie.pk, self.review.pk])

    def test_moderator_can_delete_other_users_reviews_and_average_updates(self):
        self.client.force_login(self.moderator)
        response = self.client.post(self.url, follow=True)
        self.assertFalse(Review.objects.filter(pk=self.review.pk).exists())
        self.assertEqual(response.context["movie"].average_score, 5)
        self.assertContains(response, "Review deleted successfully.")

    def test_moderator_has_no_movie_management_or_admin_access(self):
        self.client.force_login(self.moderator)
        for name, args in (("movie_add", []), ("movie_edit", [self.movie.pk]), ("movie_delete", [self.movie.pk])):
            for method in (self.client.get, self.client.post):
                self.assertEqual(method(reverse(name, args=args)).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)
        response = self.client.get(reverse("movie_detail", args=[self.movie.pk]))
        self.assertContains(response, self.url)
        self.assertContains(self.client.get(reverse("profile")), "Moderator")

    def test_regular_user_and_guest_cannot_delete(self):
        self.assertEqual(self.client.post(self.url).status_code, 302)
        self.client.force_login(self.member)
        self.assertEqual(self.client.post(self.url).status_code, 403)
        self.assertNotContains(self.client.get(reverse("movie_detail", args=[self.movie.pk])), self.url)
        self.assertTrue(Review.objects.filter(pk=self.review.pk).exists())

    def test_post_csrf_and_movie_scope_are_enforced(self):
        self.client.force_login(self.moderator)
        self.assertEqual(self.client.get(self.url).status_code, 405)
        wrong = reverse("review_delete", args=[999999, self.review.pk])
        self.assertEqual(self.client.post(wrong).status_code, 404)
        secure = Client(enforce_csrf_checks=True)
        secure.force_login(self.moderator)
        self.assertEqual(secure.post(self.url).status_code, 403)
        self.assertTrue(Review.objects.filter(pk=self.review.pk).exists())

    def test_admin_can_also_moderate_reviews(self):
        admin = get_user_model().objects.create_user("admin", is_staff=True)
        self.client.force_login(admin)
        self.assertEqual(self.client.post(self.url).status_code, 302)
        self.assertFalse(Review.objects.filter(pk=self.review.pk).exists())

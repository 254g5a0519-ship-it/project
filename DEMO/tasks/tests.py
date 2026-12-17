import json

from django.contrib.auth import get_user_model
from django.core import mail, signing
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Task


class TaskPostTests(TestCase):
    def test_task_page_loads_styled_dashboard(self):
        response = self.client.get(reverse("task-list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Add a new task")
        self.assertContains(response, "tasks/css/tasks.css")
        self.assertContains(response, "tasks/js/tasks.js")

    def test_post_creates_task_with_all_optional_fields(self):
        response = self.client.post(
            reverse("task-list"),
            {
                "title": "Plan project",
                "description": "Work on the project plan",
                "aim": "Organize the work",
                "goal": "Finish the plan",
                "dream": "Build something useful",
                "due_date": "2026-12-20",
                "priority": "high",
            },
        )

        self.assertRedirects(response, reverse("task-list"))
        task = Task.objects.get(title="Plan project")
        self.assertEqual(task.aim, "Organize the work")
        self.assertEqual(task.goal, "Finish the plan")
        self.assertEqual(task.dream, "Build something useful")
        self.assertEqual(task.due_date.isoformat(), "2026-12-20")
        self.assertEqual(task.priority, Task.Priority.HIGH)


class TaskApiMethodTests(TestCase):
    def test_api_supports_get_post_put_patch_delete_head_and_options(self):
        collection_url = reverse("task-api-list")
        create_response = self.client.post(
            collection_url,
            data=json.dumps({"title": "API task"}),
            content_type="application/json",
        )
        self.assertEqual(create_response.status_code, 201)
        task_id = create_response.json()["id"]
        detail_url = reverse("task-api-detail", args=[task_id])

        get_response = self.client.get(detail_url)
        self.assertEqual(get_response.status_code, 200)
        self.assertEqual(get_response.json()["title"], "API task")

        head_response = self.client.head(detail_url)
        self.assertEqual(head_response.status_code, 200)
        self.assertEqual(head_response.content, b"")

        options_response = self.client.options(detail_url)
        self.assertEqual(options_response.status_code, 204)
        self.assertIn("PATCH", options_response["Allow"])

        put_response = self.client.put(
            detail_url,
            data=json.dumps(
                {
                    "title": "Updated task",
                    "description": "Replaced",
                    "aim": "Focus",
                    "goal": "Finish",
                    "dream": "Succeed",
                    "due_date": "2026-12-20",
                    "priority": "high",
                    "completed": False,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(put_response.status_code, 200)
        self.assertEqual(put_response.json()["due_date"], "2026-12-20")
        self.assertEqual(put_response.json()["priority"], "high")

        patch_response = self.client.patch(
            detail_url,
            data=json.dumps({"completed": True, "priority": "low"}),
            content_type="application/json",
        )
        self.assertEqual(patch_response.status_code, 200)
        self.assertTrue(patch_response.json()["completed"])
        self.assertEqual(patch_response.json()["priority"], "low")

        delete_response = self.client.delete(detail_url)
        self.assertEqual(delete_response.status_code, 204)
        self.assertEqual(self.client.get(detail_url).status_code, 404)

        collection_options = self.client.options(collection_url)
        self.assertIn("POST", collection_options["Allow"])
        self.assertIn("GET", collection_options["Allow"])


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class RegistrationActivationTests(TestCase):
    def test_registration_emails_activation_link_to_inactive_user(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "newuser",
                "email": "newuser@example.com",
                "password1": "Strong-pass-123",
                "password2": "Strong-pass-123",
            },
        )

        self.assertEqual(response.status_code, 200)
        user = get_user_model().objects.get(username="newuser")
        self.assertFalse(user.is_active)
        self.assertContains(response, "newuser@example.com")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["newuser@example.com"])
        self.assertIn("/activate/", mail.outbox[0].body)
        self.assertNotContains(response, "/activate/")

    def test_activation_activates_user(self):
        user = get_user_model().objects.create_user(
            username="newuser",
            password="Strong-pass-123",
            is_active=False,
        )
        activation_key = signing.dumps(user.pk, salt="tasks.activation")

        response = self.client.get(
            reverse("activate", args=[activation_key])
        )

        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertRedirects(response, reverse("login"), fetch_redirect_response=False)

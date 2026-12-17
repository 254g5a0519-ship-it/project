import json
from datetime import date

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core import signing
from django.core.mail import send_mail
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import TaskForm
from .models import Task


ACTIVATION_MAX_AGE = 60 * 60 * 24
ACTIVATION_SALT = "tasks.activation"
TASK_API_FIELDS = (
    "title",
    "description",
    "aim",
    "goal",
    "dream",
    "due_date",
    "priority",
    "completed",
)
TASK_API_TEXT_FIELDS = ("title", "description", "aim", "goal", "dream")


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        fields = ("username", "email")


def register(request):
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()

            activation_key = signing.dumps(
                user.pk,
                salt=ACTIVATION_SALT,
            )
            activation_url = request.build_absolute_uri(
                reverse("activate", args=[activation_key])
            )
            send_mail(
                subject="Activate your account",
                message=(
                    "Thanks for registering. Activate your account using "
                    f"this link:\n\n{activation_url}\n\n"
                    "This link expires in 24 hours."
                ),
                from_email=None,
                recipient_list=[user.email],
            )
            return render(
                request,
                "tasks/activation_sent.html",
                {"email": user.email},
            )
    else:
        form = RegistrationForm()

    return render(request, "tasks/register.html", {"form": form})


def activate(request, activation_key):
    try:
        user_id = signing.loads(
            activation_key,
            salt=ACTIVATION_SALT,
            max_age=ACTIVATION_MAX_AGE,
        )
        user = get_user_model().objects.get(pk=user_id)
    except (signing.BadSignature, get_user_model().DoesNotExist):
        return render(request, "tasks/activation_invalid.html", status=400)

    if not user.is_active:
        user.is_active = True
        user.save(update_fields=["is_active"])

    return redirect("login")


def task_list(request):
    tasks = list(Task.objects.order_by("completed", "due_date", "-created_at"))
    if request.method == "POST":
        form = TaskForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("task-list")
    else:
        form = TaskForm()

    return render(
        request,
        "tasks/task_list.html",
        {
            "form": form,
            "tasks": tasks,
            "tasks_data": [_task_json(task) for task in tasks],
            "total_count": len(tasks),
            "completed_count": sum(task.completed for task in tasks),
        },
    )


def _task_json(task):
    return {
        "id": task.pk,
        "title": task.title,
        "description": task.description,
        "aim": task.aim,
        "goal": task.goal,
        "dream": task.dream,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "priority": task.priority,
        "completed": task.completed,
    }


def _parse_task_payload(request, *, partial):
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, JsonResponse(
            {"error": "Request body must be valid JSON."},
            status=400,
        )

    if not isinstance(payload, dict):
        return None, JsonResponse(
            {"error": "JSON body must be an object."},
            status=400,
        )

    unknown_fields = set(payload) - set(TASK_API_FIELDS)
    if unknown_fields:
        return None, JsonResponse(
            {"error": f"Unknown fields: {', '.join(sorted(unknown_fields))}"},
            status=400,
        )

    if partial:
        if not payload:
            return None, JsonResponse(
                {"error": "Provide at least one field."},
                status=400,
            )
    else:
        missing_fields = set(TASK_API_FIELDS) - set(payload)
        if missing_fields:
            return None, JsonResponse(
                {"error": f"Missing fields: {', '.join(sorted(missing_fields))}"},
                status=400,
            )

    for field in TASK_API_TEXT_FIELDS:
        if field in payload and not isinstance(payload[field], str):
            return None, JsonResponse(
                {"error": f"'{field}' must be a string."},
                status=400,
            )
    if "completed" in payload and type(payload["completed"]) is not bool:
        return None, JsonResponse(
            {"error": "'completed' must be a boolean."},
            status=400,
        )
    if "due_date" in payload and payload["due_date"] is not None:
        if not isinstance(payload["due_date"], str):
            return None, JsonResponse(
                {"error": "'due_date' must be a YYYY-MM-DD string or null."},
                status=400,
            )
        try:
            parsed_due_date = date.fromisoformat(payload["due_date"])
        except ValueError:
            return None, JsonResponse(
                {"error": "'due_date' must be a valid YYYY-MM-DD date."},
                status=400,
            )
        if parsed_due_date.isoformat() != payload["due_date"]:
            return None, JsonResponse(
                {"error": "'due_date' must use the YYYY-MM-DD format."},
                status=400,
            )
        payload["due_date"] = parsed_due_date
    if "priority" in payload and payload["priority"] not in Task.Priority.values:
        return None, JsonResponse(
            {"error": "'priority' must be 'low', 'medium', or 'high'."},
            status=400,
        )
    if "title" in payload and not payload["title"].strip():
        return None, JsonResponse(
            {"error": "'title' cannot be blank."},
            status=400,
        )

    return payload, None


def task_api(request, task_id=None):
    collection_methods = ("GET", "POST", "HEAD", "OPTIONS")
    resource_methods = ("GET", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
    allowed_methods = collection_methods if task_id is None else resource_methods

    if request.method == "OPTIONS":
        response = HttpResponse(status=204)
        response["Allow"] = ", ".join(allowed_methods)
        return response

    if request.method not in allowed_methods:
        response = JsonResponse({"error": "Method not allowed."}, status=405)
        response["Allow"] = ", ".join(allowed_methods)
        return response

    task = None
    if task_id is not None:
        try:
            task = Task.objects.get(pk=task_id)
        except Task.DoesNotExist:
            return JsonResponse({"error": "Task not found."}, status=404)

    if request.method in ("GET", "HEAD"):
        if task is None:
            data = {"tasks": [_task_json(item) for item in Task.objects.all()]}
        else:
            data = _task_json(task)
        return JsonResponse(data)

    if request.method == "POST":
        payload, error = _parse_task_payload(request, partial=True)
        if error:
            return error
        if "title" not in payload:
            return JsonResponse({"error": "'title' is required."}, status=400)
        task = Task.objects.create(**payload)
        return JsonResponse(_task_json(task), status=201)

    if request.method in ("PUT", "PATCH"):
        payload, error = _parse_task_payload(
            request,
            partial=request.method == "PATCH",
        )
        if error:
            return error
        for field, value in payload.items():
            setattr(task, field, value)
        task.save()
        return JsonResponse(_task_json(task))

    task.delete()
    return HttpResponse(status=204)

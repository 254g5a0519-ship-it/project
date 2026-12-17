from django import forms

from .models import Task


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "What needs doing?"}),
            "description": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Add a few details..."}
            ),
            "aim": forms.Textarea(attrs={"rows": 2, "placeholder": "The aim"}),
            "goal": forms.Textarea(attrs={"rows": 2, "placeholder": "The goal"}),
            "dream": forms.Textarea(attrs={"rows": 2, "placeholder": "The dream"}),
            "due_date": forms.DateInput(attrs={"type": "date"}),
        }
        fields = (
            "title",
            "description",
            "aim",
            "goal",
            "dream",
            "due_date",
            "priority",
        )

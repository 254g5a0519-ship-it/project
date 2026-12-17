from django.contrib import admin


from .models import Task

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin): 
    list_display = ('title', 'due_date', 'priority', 'completed', 'created_at', 'updated_at')
    list_filter = ('completed', 'priority', 'due_date', 'created_at', 'updated_at')
    search_fields = ('title', 'description', 'aim', 'goal', 'dream')
    fields = ('title', 'description', 'aim', 'goal', 'dream', 'due_date', 'priority', 'completed')

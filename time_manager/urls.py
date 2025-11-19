from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),

    # наше API
    path('api/', include('tasks.urls')),
]

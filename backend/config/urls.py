from django.urls import path

from accounts.api import api

urlpatterns: list[object] = [
    path("api/v1/", api.urls),
]

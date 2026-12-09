from django.urls import path

import forms.api  # noqa: F401  (registers the form routes on the API)
from accounts.api import api

urlpatterns: list[object] = [
    path("api/v1/", api.urls),
]

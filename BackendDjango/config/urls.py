
from django.urls import include, path

urlpatterns = [
    path("", include("edumart_api.urls")),
]

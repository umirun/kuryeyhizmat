from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("branches", views.BranchViewSet)
router.register("parcels", views.ParcelViewSet, basename="parcel")

urlpatterns = [
    path("price/", views.PriceView.as_view(), name="price"),
    path("track/<str:code>/", views.TrackView.as_view(), name="track"),
] + router.urls

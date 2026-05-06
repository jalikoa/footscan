from django.urls import path
from . import views

app_name = "models3d"

urlpatterns = [
    path("",                                                  views.FootModelListView.as_view(),          name="model-list"),
    path("<uuid:model_id>/",                                  views.FootModelDetailView.as_view(),        name="model-detail"),
    path("<uuid:model_id>/preview-url/",                      views.PreviewURLView.as_view(),             name="preview-url"),
    path("<uuid:model_id>/stl-url/",                          views.STLURLView.as_view(),                 name="stl-url"),
    path("<uuid:model_id>/customizations/",                   views.CustomizationListCreateView.as_view(), name="customization-list"),
    path("<uuid:model_id>/customizations/<uuid:cid>/",        views.CustomizationDetailView.as_view(),    name="customization-detail"),
    path("<uuid:model_id>/customizations/<uuid:cid>/set-active/", views.SetActiveCustomizationView.as_view(), name="customization-set-active"),
]
from django.urls import path
from . import views

app_name = "users"

urlpatterns = [
    path("profile/",                           views.ProfileView.as_view(),          name="profile"),
    path("addresses/",                         views.AddressListCreateView.as_view(), name="address-list"),
    path("addresses/<uuid:address_id>/",       views.AddressDetailView.as_view(),    name="address-detail"),
    path("addresses/<uuid:address_id>/set-default/", views.SetDefaultAddressView.as_view(), name="address-set-default"),
    path("consent/",                           views.ConsentListView.as_view(),       name="consent-list"),
    path("consent/grant/",                     views.ConsentGrantView.as_view(),      name="consent-grant"),
    path("consent/revoke/",                    views.ConsentRevokeView.as_view(),     name="consent-revoke"),
    path("data-export/",                       views.DataExportView.as_view(),        name="data-export"),
    path("data-delete/",                       views.DataDeleteView.as_view(),        name="data-delete"),
]
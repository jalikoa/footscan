"""
FootScan — Authentication URL Routes
"""
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

app_name = "authentication"

urlpatterns = [
    # Registration & email verification
    path("register/",          views.RegisterView.as_view(),       name="register"),
    path("verify-email/",      views.VerifyEmailView.as_view(),    name="verify-email"),
    path("resend-otp/",        views.ResendOTPView.as_view(),      name="resend-otp"),

    # Login / Logout
    path("login/",             views.LoginView.as_view(),          name="login"),
    path("logout/",            views.LogoutView.as_view(),         name="logout"),

    # JWT token refresh (reads httpOnly cookie)
    path("token/refresh/",     TokenRefreshView.as_view(),         name="token-refresh"),

    # Password management
    path("forgot-password/",   views.ForgotPasswordView.as_view(), name="forgot-password"),
    path("verify-otp/",        views.VerifyOTPView.as_view(),      name="verify-otp"),
    path("reset-password/",    views.ResetPasswordView.as_view(),  name="reset-password"),

    # Current user (used by React AuthContext on app load)
    path("me/",                views.MeView.as_view(),             name="me"),
]
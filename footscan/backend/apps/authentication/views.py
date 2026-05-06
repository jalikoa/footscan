"""
FootScan — Authentication Views
"""
from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from utils.audit import log_action
from .models import AuditLog
from .serializers import (
    RegisterSerializer, LoginSerializer, VerifyEmailSerializer,
    ResendOTPSerializer, ForgotPasswordSerializer, VerifyOTPSerializer,
    ResetPasswordSerializer, UserMeSerializer,
)
from .services import AuthService


def _get_client_ip(request):
    x_forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    return x_forwarded.split(",")[0] if x_forwarded else request.META.get("REMOTE_ADDR")


def _set_refresh_cookie(response, token: str):
    """Set httpOnly, Secure, SameSite refresh token cookie."""
    response.set_cookie(
        key="refresh_token",
        value=token,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="Strict",
        max_age=settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds(),
        path="/api/v1/auth/token/refresh/",
    )


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = AuthService.register(serializer.validated_data)
        log_action(AuditLog.Action.REGISTER, user, request, success=True)
        return Response(
            {"message": "Registration successful. Check your email for verification code."},
            status=status.HTTP_201_CREATED
        )


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = AuthService.verify_email(serializer.validated_data)
        log_action(AuditLog.Action.EMAIL_VERIFY, user, request, success=True)
        return Response({"message": "Email verified. You can now log in."})


class ResendOTPView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = ResendOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        AuthService.resend_otp(serializer.validated_data["email"])
        return Response({"message": "New verification code sent."})


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ip = _get_client_ip(request)

        user, tokens = AuthService.login(serializer.validated_data, ip)

        # Update last login IP
        user.last_login_ip = ip
        user.save(update_fields=["last_login_ip"])

        log_action(AuditLog.Action.LOGIN, user, request, success=True)

        response = Response({
            "access": tokens["access"],
            "user": UserMeSerializer(user).data,
        })
        _set_refresh_cookie(response, tokens["refresh"])
        return response


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.COOKIES.get("refresh_token")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except TokenError:
                pass  # already invalid, continue logout

        log_action(AuditLog.Action.LOGOUT, request.user, request, success=True)

        response = Response({"message": "Logged out."})
        response.delete_cookie("refresh_token", path="/api/v1/auth/token/refresh/")
        return response


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Always return success to prevent email enumeration
        AuthService.send_password_reset_otp(serializer.validated_data["email"])
        return Response({"message": "If that email exists, a reset code has been sent."})


class VerifyOTPView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reset_token = AuthService.verify_password_reset_otp(serializer.validated_data)
        return Response({"reset_token": reset_token})


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = AuthService.reset_password(serializer.validated_data)
        log_action(AuditLog.Action.PASSWORD_RESET, user, request, success=True)
        return Response({"message": "Password reset successful. Please log in."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Called by React AuthContext on every app load.
        Returns full user data to populate context.
        """
        return Response(UserMeSerializer(request.user).data)
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import User
from .permissions import IsAdminOrOrganizer, IsAdminRole
from .serializers import (
    AdminCreateUserSerializer,
    AdminUpdateUserSerializer,
    BlockUserSerializer,
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    PublicRegisterSerializer,
    ResetPasswordSerializer,
    UserSerializer,
)
from .services import (
    authenticate_user,
    blacklist_refresh_token,
    block_or_unblock_user,
    change_user_password,
    create_password_reset_otp,
    get_dashboard_redirect,
    reset_password_with_otp,
)


class RegisterView(APIView):
    """Public registration endpoint for Players, Organizers, and Viewers."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    def post(self, request):
        serializer = PublicRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                "message": "Account registered successfully.",
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """
    Authenticate user via username or email and return JWT tokens + redirect route.
    References: SRS-20..SRS-24, UC-06.
    """

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = authenticate_user(
            identifier=serializer.validated_data["identifier"],
            password=serializer.validated_data["password"],
        )
        return Response(
            {
                "message": "Login successful.",
                "access": result["access"],
                "refresh": result["refresh"],
                "redirect_to": result["redirect_to"],
                "user": UserSerializer(result["user"]).data,
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    """Invalidate refresh JWT token on logout (SRS-33..SRS-35, UC-09)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        blacklist_refresh_token(serializer.validated_data["refresh"])
        return Response({"message": "Logged out successfully."}, status=status.HTTP_200_OK)


class MeView(APIView):
    """Return or update basic account/onboarding state for the authenticated user."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            {
                "user": UserSerializer(request.user).data,
                "redirect_to": get_dashboard_redirect(request.user.role),
            }
        )

    def patch(self, request):
        allowed = {}
        if "onboarding_completed" in request.data:
            allowed["onboarding_completed"] = bool(request.data["onboarding_completed"])
        if "contact_number" in request.data:
            allowed["contact_number"] = str(request.data["contact_number"]).strip()
        if "full_name" in request.data and str(request.data["full_name"]).strip():
            allowed["full_name"] = str(request.data["full_name"]).strip()
        for k, v in allowed.items():
            setattr(request.user, k, v)
        if allowed:
            request.user.save(update_fields=list(allowed.keys()) + ["updated_at"])
        return Response({"user": UserSerializer(request.user).data})


class ChangePasswordView(APIView):
    """Allow authenticated users to change their password (SRS-25..SRS-28, UC-07)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        change_user_password(
            user=request.user,
            current_password=serializer.validated_data["current_password"],
            new_password=serializer.validated_data["new_password"],
        )
        return Response(
            {"message": "Password changed successfully."},
            status=status.HTTP_200_OK,
        )


class ForgotPasswordView(APIView):
    """Send password reset OTP to registered email (SRS-29..SRS-30, UC-08)."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "forgot_password"

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        create_password_reset_otp(serializer.validated_data["email"])
        return Response(
            {"message": "Password reset OTP has been sent to your registered email."},
            status=status.HTTP_200_OK,
        )


class ResetPasswordView(APIView):
    """Reset password using email + OTP (SRS-31..SRS-32, UC-08)."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "reset_password"

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reset_password_with_otp(
            email=serializer.validated_data["email"],
            otp_code=serializer.validated_data["otp_code"],
            new_password=serializer.validated_data["new_password"],
        )
        return Response(
            {"message": "Password has been reset successfully. You can now log in."},
            status=status.HTTP_200_OK,
        )


class UserViewSet(viewsets.ModelViewSet):
    """
    Admin user management endpoints: list, search, filter, create, view, update, block.
    References: SRS-01..SRS-19, UC-01..UC-05.
    """

    queryset = User.objects.all().order_by("-created_at")
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["role", "status"]  # SRS-18
    search_fields = ["full_name", "username", "email"]  # SRS-06, SRS-18
    ordering_fields = ["created_at", "username", "full_name"]
    http_method_names = ["get", "post", "patch", "put", "head", "options"]

    def get_permissions(self):
        # UC-02 allows Admin & Organizer to view/search users; Admin owns list/create/update/block
        if self.action == "retrieve":
            return [IsAdminOrOrganizer()]
        return [IsAdminRole()]

    def get_serializer_class(self):
        if self.action == "create":
            return AdminCreateUserSerializer
        if self.action in ("update", "partial_update"):
            return AdminUpdateUserSerializer
        return UserSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                "message": "User created successfully.",
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        # Stop the last admin from locking everyone out by demoting themselves.
        new_role = request.data.get("role")
        if instance.pk == request.user.pk and new_role and new_role != instance.role:
            raise ValidationError({"role": ["Administrators cannot change their own role."]})
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                "message": "User updated successfully.",
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"], url_path="block")
    def block(self, request, pk=None):
        """Block or unblock a user account (SRS-12..SRS-15, UC-04)."""
        target_user = self.get_object()
        if target_user.pk == request.user.pk:
            raise ValidationError({"detail": "Administrators cannot block their own account."})

        serializer = BlockUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        action_name = serializer.validated_data["action"]
        updated_user = block_or_unblock_user(target_user, action=action_name)

        verb = "unblocked" if action_name == "unblock" else "blocked"
        return Response(
            {
                "message": f"User {updated_user.username} has been {verb}.",
                "user": UserSerializer(updated_user).data,
            },
            status=status.HTTP_200_OK,
        )

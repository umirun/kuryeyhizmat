from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .filters import BranchFilter
from .models import Branch, Parcel, calculate_price
from .permissions import IsAdminOrReadOnly, IsClient, IsCourier
from .serializers import (
    BranchSerializer,
    ParcelSerializer,
    PriceQuerySerializer,
    StatusChangeSerializer,
    TrackSerializer,
)


class TrackRateThrottle(AnonRateThrottle):
    """Kuzatuv kodini terib topishdan himoya."""

    scope = "track"
    rate = "30/min"


class BranchViewSet(viewsets.ModelViewSet):
    queryset = Branch.objects.all()
    serializer_class = BranchSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_class = BranchFilter
    search_fields = ["name", "address", "city"]
    ordering_fields = ["city", "opens", "closes"]


class PriceView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Narxni oldindan hisoblash",
        parameters=[PriceQuerySerializer],
        responses=inline_serializer(
            "PriceResult",
            {"price": serializers.IntegerField(), "kg": serializers.IntegerField(), "intercity": serializers.BooleanField()},
        ),
    )
    def get(self, request):
        query = PriceQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        return Response({
            "price": calculate_price(data["from_branch"], data["to_branch"], data["weight_g"]),
            "kg": -(-data["weight_g"] // 1000),
            "intercity": data["from_branch"].city != data["to_branch"].city,
        })


class TrackView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [TrackRateThrottle]

    @extend_schema(summary="Posilkani kuzatuv kodi bo'yicha kuzatish", responses=TrackSerializer)
    def get(self, request, code):
        parcel = get_object_or_404(
            Parcel.objects.select_related("from_branch", "to_branch").prefetch_related("events"),
            tracking_code=code.upper(),
        )
        return Response(TrackSerializer(parcel).data)


class ParcelViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ParcelSerializer
    filterset_fields = ["status", "to_branch", "from_branch", "tracking_code"]
    search_fields = ["tracking_code", "receiver_name"]
    ordering_fields = ["created_at", "price", "weight_g"]

    def get_permissions(self):
        if self.action == "create":
            return [IsClient()]
        if self.action in ("take", "set_status"):
            return [IsCourier()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = Parcel.objects.select_related("from_branch", "to_branch", "sender", "courier").prefetch_related("events")
        user = self.request.user
        if not user.is_authenticated:
            return queryset.none()
        if user.is_staff:
            return queryset
        if user.role == "courier":
            # Hali hech kim olmagan posilkalar va o'zi olganlari
            return queryset.filter(Q(status=Parcel.Status.CREATED, courier__isnull=True) | Q(courier=user))
        return queryset.filter(sender=user)

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)

    def fresh(self, parcel):
        return Response(self.get_serializer(self.get_queryset().get(pk=parcel.pk)).data)

    @extend_schema(summary="Posilkani yetkazishga olish", request=None, responses=ParcelSerializer)
    @action(detail=True, methods=["post"])
    def take(self, request, pk=None):
        parcel = self.get_object()
        # Ikki kuryer bir vaqtda bossa ham, update() faqat bittasiga ruxsat beradi
        taken = Parcel.objects.filter(pk=parcel.pk, status=Parcel.Status.CREATED, courier__isnull=True).update(
            status=Parcel.Status.IN_TRANSIT, courier=request.user
        )
        if not taken:
            raise ValidationError({"detail": "Bu posilkani boshqa kuryer olgan yoki u bekor qilingan."})
        parcel.refresh_from_db()
        parcel.add_event(f"Kuryer {request.user.username} posilkani oldi.")
        return self.fresh(parcel)

    @extend_schema(summary="Holatni o'zgartirish", request=StatusChangeSerializer, responses=ParcelSerializer)
    @action(detail=True, methods=["post"], url_path="status")
    def set_status(self, request, pk=None):
        parcel = self.get_object()
        if parcel.courier_id != request.user.id:
            raise PermissionDenied("Holatni faqat posilkani olgan kuryer o'zgartiradi.")
        data = StatusChangeSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        new_status = data.validated_data["status"]
        if new_status not in Parcel.NEXT_STATUS.get(parcel.status, []):
            raise ValidationError({"status": f"'{parcel.get_status_display()}' holatidan bu holatga o'tib bo'lmaydi."})
        parcel.status = new_status
        parcel.save(update_fields=["status"])
        parcel.add_event(data.validated_data.get("note", ""))
        return self.fresh(parcel)

    @extend_schema(summary="Posilkani bekor qilish", request=None, responses=ParcelSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        parcel = self.get_object()
        if parcel.sender_id != request.user.id:
            raise PermissionDenied("Faqat jo'natuvchi bekor qila oladi.")
        if parcel.status != Parcel.Status.CREATED or parcel.courier_id:
            raise ValidationError({"detail": "Kuryer olgan posilkani bekor qilib bo'lmaydi."})
        parcel.status = Parcel.Status.CANCELLED
        parcel.save(update_fields=["status"])
        parcel.add_event("Jo'natuvchi bekor qildi.")
        return self.fresh(parcel)

    @extend_schema(summary="Yo'l varaqasini yuklab olish", responses={200: OpenApiTypes.BINARY})
    @action(detail=True, methods=["get"])
    def waybill(self, request, pk=None):
        parcel = self.get_object()
        price = f"{parcel.price:,}".replace(",", " ")
        lines = [
            "YO'L VARAQASI",
            f"Kuzatuv kodi: {parcel.tracking_code}",
            f"Jo'natuvchi: {parcel.sender.username}",
            f"Qayerdan: {parcel.from_branch}",
            f"Qayerga: {parcel.to_branch}",
            f"Qabul qiluvchi: {parcel.receiver_name}, {parcel.receiver_phone}",
            f"Og'irligi: {parcel.weight_g / 1000:g} kg",
            f"Narxi: {price} so'm",
            f"Holati: {parcel.get_status_display()}",
        ]
        response = HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{parcel.tracking_code}.txt"'
        return response

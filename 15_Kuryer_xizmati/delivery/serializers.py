from rest_framework import serializers

from .models import Branch, Parcel, StatusEvent, calculate_price


def mask_name(name):
    """Aziz Karimov -> A*** K***"""
    return " ".join(f"{part[0]}***" for part in name.split())


class BranchSerializer(serializers.ModelSerializer):
    is_open = serializers.SerializerMethodField()

    class Meta:
        model = Branch
        fields = ["id", "name", "city", "address", "phone", "opens", "closes", "is_active", "is_open"]

    def get_is_open(self, obj) -> bool:
        return obj.is_open_now()

    def validate(self, attrs):
        opens = attrs.get("opens", getattr(self.instance, "opens", None))
        closes = attrs.get("closes", getattr(self.instance, "closes", None))
        if opens and closes and closes <= opens:
            raise serializers.ValidationError({"closes": "Yopilish vaqti ochilish vaqtidan keyin bo'lsin."})
        return attrs


class StatusEventSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = StatusEvent
        fields = ["status", "status_display", "note", "created_at"]


class ParcelSerializer(serializers.ModelSerializer):
    # Faqat ishlayotgan filiallarni tanlash mumkin
    from_branch = serializers.PrimaryKeyRelatedField(queryset=Branch.objects.filter(is_active=True))
    to_branch = serializers.PrimaryKeyRelatedField(queryset=Branch.objects.filter(is_active=True))
    from_branch_name = serializers.StringRelatedField(source="from_branch")
    to_branch_name = serializers.StringRelatedField(source="to_branch")
    sender_name = serializers.CharField(source="sender.username", read_only=True)
    courier_name = serializers.CharField(source="courier.username", read_only=True, default=None)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    events = StatusEventSerializer(many=True, read_only=True)

    class Meta:
        model = Parcel
        fields = [
            "id", "tracking_code", "from_branch", "from_branch_name", "to_branch", "to_branch_name",
            "receiver_name", "receiver_phone", "weight_g", "description", "price", "status",
            "status_display", "sender_name", "courier_name", "events", "created_at",
        ]
        read_only_fields = ["price", "status"]

    def validate(self, attrs):
        if attrs["from_branch"] == attrs["to_branch"]:
            raise serializers.ValidationError({"to_branch": "Jo'natish va qabul filiali bir xil bo'lmasin."})
        return attrs

    def create(self, validated_data):
        # Narxni mijoz emas, server hisoblaydi
        validated_data["price"] = calculate_price(
            validated_data["from_branch"], validated_data["to_branch"], validated_data["weight_g"]
        )
        parcel = super().create(validated_data)
        parcel.add_event("Posilka filialda qabul qilindi.")
        return parcel


class StatusChangeSerializer(serializers.Serializer):
    # Ruxsat etilgan qiymatni view NEXT_STATUS bo'yicha tekshiradi
    status = serializers.CharField(max_length=12, help_text="arrived yoki delivered")
    note = serializers.CharField(max_length=200, required=False, allow_blank=True)


class PriceQuerySerializer(serializers.Serializer):
    from_branch = serializers.PrimaryKeyRelatedField(queryset=Branch.objects.filter(is_active=True))
    to_branch = serializers.PrimaryKeyRelatedField(queryset=Branch.objects.filter(is_active=True))
    weight_g = serializers.IntegerField(min_value=100, max_value=30000)


class TrackSerializer(serializers.ModelSerializer):
    """Ochiq kuzatish: telefon va to'liq ism chiqmaydi."""

    receiver = serializers.SerializerMethodField()
    from_city = serializers.CharField(source="from_branch.city")
    to_city = serializers.CharField(source="to_branch.city")
    status_display = serializers.CharField(source="get_status_display")
    events = StatusEventSerializer(many=True)

    class Meta:
        model = Parcel
        fields = ["tracking_code", "receiver", "from_city", "to_city", "status", "status_display", "events"]

    def get_receiver(self, obj) -> str:
        return mask_name(obj.receiver_name)

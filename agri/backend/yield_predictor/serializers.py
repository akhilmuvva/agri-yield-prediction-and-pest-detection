from rest_framework import serializers
from .models import YieldPredictionResult, CategoryPreset


class YieldPredictionSerializer(serializers.ModelSerializer):
    class Meta:
        model = YieldPredictionResult
        fields = ['id', 'input_data', 'predicted_yield', 'confidence', 'created_at']


class YieldRequestSerializer(serializers.Serializer):
    # Keep the allowed crops in sync with frontend options when possible
    ALLOWED_CROPS = ["Wheat", "Rice", "Maize", "Cotton", "Sugarcane"]

    crop = serializers.CharField(required=True, allow_blank=False)
    # sensible max/min bounds to catch out-of-range submissions
    fertilizer_quantity = serializers.FloatField(required=True, min_value=0, max_value=10000)
    rainfall = serializers.FloatField(required=True, min_value=0, max_value=20000)
    # optional extra features: a list of numeric values provided by advanced users
    extra_features = serializers.ListField(
        child=serializers.FloatField(), required=False, allow_empty=True
    )

    def validate_crop(self, value):
        if len(value) > 100:
            raise serializers.ValidationError('crop name too long')
        if value not in self.ALLOWED_CROPS:
            raise serializers.ValidationError(f'unsupported crop; allowed: {", ".join(self.ALLOWED_CROPS)}')
        return value


class CategoryPresetSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoryPreset
        fields = ['id', 'name', 'config', 'is_default', 'created_at', 'updated_at']

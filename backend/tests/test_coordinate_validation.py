import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.schemas.recommendation import CropRecommendationRequest


client = TestClient(app)


@pytest.mark.parametrize(
    ("latitude", "longitude"),
    [
        (True, 47),
        ("-18.9", 47),
        (float("inf"), 47),
        (float("nan"), 47),
    ],
)
def test_coordinates_reject_unexpected_types_and_non_finite_values(
    latitude,
    longitude,
):
    if isinstance(latitude, float) and not (
        -90 <= latitude <= 90
    ):
        with pytest.raises(ValidationError):
            CropRecommendationRequest.model_validate({
                "latitude": latitude,
                "longitude": longitude,
            })
        return

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={"latitude": latitude, "longitude": longitude},
    )
    assert response.status_code == 422

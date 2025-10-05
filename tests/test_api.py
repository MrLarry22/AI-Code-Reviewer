import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

class TestAPI:
    """Test cases for the FastAPI application"""
    
    def test_root_endpoint(self):
        """Test the root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        assert "AI-Powered Code Review Assistant" in response.json()["message"]
    
    def test_health_endpoint(self):
        """Test the health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
    
    def test_metrics_endpoint(self):
        """Test the metrics endpoint"""
        response = client.get("/metrics")
        assert response.status_code == 200
        metrics = response.json()
        assert "total_reviews" in metrics
        assert "average_response_time" in metrics
        assert "accuracy_rate" in metrics
    
    def test_webhook_missing_data(self):
        """Test webhook with missing data"""
        response = client.post("/webhook/github", json={})
        assert response.status_code == 400
    
    def test_webhook_unsupported_action(self):
        """Test webhook with unsupported action"""
        payload = {
            "action": "closed",
            "pull_request": {"number": 1},
            "repository": {"full_name": "test/repo"}
        }
        response = client.post("/webhook/github", json=payload)
        assert response.status_code == 200

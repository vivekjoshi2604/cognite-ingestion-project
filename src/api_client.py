
import os
import requests

from dotenv import load_dotenv
from logger_config import logger

# Load environment variables
load_dotenv()

# Read configuration from .env
CDF_BASE_URL = os.getenv("CDF_BASE_URL")
CDF_PROJECT = os.getenv("CDF_PROJECT")
CDF_TOKEN = os.getenv("CDF_TOKEN")

# Debug configuration (never print the token)
print("Base URL:", CDF_BASE_URL)
print("Project:", CDF_PROJECT)
print("Token loaded:", bool(CDF_TOKEN))


def create_session():

    if not all([CDF_BASE_URL, CDF_PROJECT, CDF_TOKEN]):
        raise ValueError(
            "Missing Cognite configuration in .env"
        )

    session = requests.Session()

    session.headers.update({
        "Authorization": f"Bearer {CDF_TOKEN}",
        "Content-Type": "application/json"
    })

    return session


def test_cognite_connection():

    session = create_session()

    url = (
        f"{CDF_BASE_URL}/api/v1/projects/"
        f"{CDF_PROJECT}/timeseries"
    )

    try:
        response = session.get(
            url,
            params={"limit": 1},
            timeout=30
        )

        response.raise_for_status()

        logger.info("Successfully connected to Cognite")
        print("Cognite connection successful!")

        return response.json()

    except requests.RequestException:
        logger.exception("Cognite connection failed")
        raise


if __name__ == "__main__":
    test_cognite_connection()

#!/usr/bin/env python3
"""
Initialize Qdrant collections for StockPilot.

Creates the "brokerage_reports" collection with:
- Vector size: 1024 (BGE-M3 dimension)
- Distance: Cosine
- Payload indexes for filtering

Usage:
    python scripts/init_qdrant.py
"""

import asyncio
import os
import sys

from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PayloadSchemaType,
)

load_dotenv()

QDRANT_URL = os.environ.get("QDRANT_URL", "http://localhost:6333")

COLLECTION_NAME = "brokerage_reports"
VECTOR_SIZE = 1024  # BGE-M3 dense embedding dimension


def init_qdrant() -> None:
    """Create and configure Qdrant collections."""
    client = QdrantClient(url=QDRANT_URL)

    print(f"Connecting to Qdrant at {QDRANT_URL}...")

    # Check if collection already exists
    collections = client.get_collections().collections
    existing_names = [c.name for c in collections]

    if COLLECTION_NAME in existing_names:
        print(f"Collection '{COLLECTION_NAME}' already exists.")
        response = input("Recreate? This will delete all existing data. [y/N]: ").strip().lower()
        if response == "y":
            client.delete_collection(COLLECTION_NAME)
            print(f"Deleted existing collection '{COLLECTION_NAME}'")
        else:
            print("Skipping collection creation.")
            _ensure_payload_indexes(client)
            return

    # Create brokerage_reports collection
    print(f"Creating collection '{COLLECTION_NAME}'...")
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(
            size=VECTOR_SIZE,
            distance=Distance.COSINE,
            on_disk=False,
        ),
    )
    print(f"Created collection '{COLLECTION_NAME}' (dim={VECTOR_SIZE}, metric=cosine)")

    # Create payload indexes for efficient filtering
    _ensure_payload_indexes(client)

    # Verify
    info = client.get_collection(COLLECTION_NAME)
    print(f"\nCollection info:")
    print(f"  Name: {COLLECTION_NAME}")
    print(f"  Vectors: {info.config.params.vectors}")
    print(f"  Points count: {info.points_count}")
    print("\nQdrant initialization complete.")


def _ensure_payload_indexes(client: QdrantClient) -> None:
    """Create payload indexes for common filter fields."""
    indexes = [
        ("stock_symbol", PayloadSchemaType.KEYWORD),
        ("brokerage_firm", PayloadSchemaType.KEYWORD),
        ("published_at", PayloadSchemaType.DATETIME),
        ("report_id", PayloadSchemaType.KEYWORD),
    ]

    for field_name, schema_type in indexes:
        try:
            client.create_payload_index(
                collection_name=COLLECTION_NAME,
                field_name=field_name,
                field_schema=schema_type,
            )
            print(f"  Index created: {field_name} ({schema_type})")
        except Exception as e:
            # Index may already exist
            print(f"  Index '{field_name}' skipped: {e}")


if __name__ == "__main__":
    init_qdrant()

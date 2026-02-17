"""Debug script to test Amadeus API connection."""

from dotenv import load_dotenv
load_dotenv()

from amadeus import Client, ResponseError
import os

print("=" * 50)
print("Amadeus API Debug Test")
print("=" * 50)

# Check credentials
client_id = os.getenv("AMADEUS_CLIENT_ID", "")
client_secret = os.getenv("AMADEUS_CLIENT_SECRET", "")

print(f"\nClient ID: {client_id[:10]}..." if len(client_id) > 10 else f"\nClient ID: {client_id}")
print(f"Client Secret: {client_secret[:5]}..." if len(client_secret) > 5 else f"Client Secret: {client_secret}")

if not client_id or not client_secret:
    print("\n❌ ERROR: Amadeus credentials not set!")
    print("Please set AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET in .env")
    exit(1)

print("\nInitializing Amadeus client...")

try:
    client = Client(
        client_id=client_id,
        client_secret=client_secret,
    )
    print("✓ Client initialized")
except Exception as e:
    print(f"❌ Failed to initialize client: {e}")
    exit(1)

print("\nSearching for flights MIA -> JFK on 2026-03-10...")

try:
    response = client.shopping.flight_offers_search.get(
        originLocationCode="MIA",
        destinationLocationCode="JFK",
        departureDate="2026-03-10",
        adults=1,
        nonStop="true",
        max=5,
    )
    
    print(f"✓ Search successful!")
    print(f"  Found {len(response.data)} flights")
    
    if response.data:
        flight = response.data[0]
        price = flight.get("price", {})
        print(f"\n  First flight:")
        print(f"    Price: {price.get('currency', 'USD')} {price.get('total', 'N/A')}")
        
        itinerary = flight.get("itineraries", [{}])[0]
        segments = itinerary.get("segments", [])
        if segments:
            seg = segments[0]
            print(f"    Carrier: {seg.get('carrierCode', '??')}{seg.get('number', '???')}")
            print(f"    Departure: {seg.get('departure', {}).get('at', 'N/A')}")

except ResponseError as e:
    print(f"\n❌ Amadeus API Error:")
    print(f"  Status: {e.response.status_code if hasattr(e, 'response') else 'N/A'}")
    print(f"  Error: {e}")
    
    # Try to get more details
    if hasattr(e, 'response') and hasattr(e.response, 'result'):
        print(f"  Details: {e.response.result}")

except Exception as e:
    print(f"\n❌ Unexpected error: {type(e).__name__}: {e}")

print("\n" + "=" * 50)

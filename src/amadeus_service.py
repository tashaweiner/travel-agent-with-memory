"""Amadeus API client wrapper for flight search functionality."""

from datetime import datetime
from typing import Any, Optional

from amadeus import Client, ResponseError

from .config import config


class AmadeusService:
    """Service class for interacting with the Amadeus Flight API.
    
    Provides methods for searching flights and formatting results
    for display to users.
    """
    
    def __init__(self):
        """Initialize the Amadeus client with credentials from config."""
        if not config.amadeus_client_id or not config.amadeus_client_secret:
            raise ValueError(
                "Amadeus credentials not configured. "
                "Set AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET environment variables."
            )
        
        self.client = Client(
            client_id=config.amadeus_client_id,
            client_secret=config.amadeus_client_secret,
        )
    
    def search_flights(
        self,
        origin: str,
        destination: str,
        date: str,
        adults: int = 1,
        non_stop: bool = True,
        max_results: int = 10,
    ) -> dict[str, Any]:
        """Search for flights between two airports.
        
        Args:
            origin: Origin airport IATA code (e.g., 'JFK')
            destination: Destination airport IATA code (e.g., 'LAX')
            date: Departure date in YYYY-MM-DD format
            adults: Number of adult passengers (default: 1)
            non_stop: If True, only return direct flights (default: True)
            max_results: Maximum number of flight offers to return (default: 10)
            
        Returns:
            dict: Dictionary containing flight search results with keys:
                - 'success': bool indicating if search was successful
                - 'data': list of flight offers if successful
                - 'error': error message if unsuccessful
                - 'count': number of flights found
        """
        # Validate inputs
        origin = origin.upper().strip()
        destination = destination.upper().strip()
        
        if len(origin) != 3 or len(destination) != 3:
            return {
                "success": False,
                "error": "Airport codes must be 3-letter IATA codes (e.g., 'JFK', 'LAX')",
                "data": [],
                "count": 0,
            }
        
        # Validate date format
        try:
            departure_date = datetime.strptime(date, "%Y-%m-%d")
            if departure_date.date() < datetime.now().date():
                return {
                    "success": False,
                    "error": "Departure date must be in the future",
                    "data": [],
                    "count": 0,
                }
        except ValueError:
            return {
                "success": False,
                "error": "Date must be in YYYY-MM-DD format (e.g., '2026-03-15')",
                "data": [],
                "count": 0,
            }
        
        try:
            response = self.client.shopping.flight_offers_search.get(
                originLocationCode=origin,
                destinationLocationCode=destination,
                departureDate=date,
                adults=adults,
                nonStop="true" if non_stop else "false",
                max=max_results,
            )
            
            return {
                "success": True,
                "data": response.data,
                "count": len(response.data),
                "error": None,
            }
            
        except ResponseError as e:
            error_message = str(e)
            # Parse common Amadeus errors for user-friendly messages
            if "INVALID" in error_message.upper():
                error_message = f"Invalid airport code. Please check that '{origin}' and '{destination}' are valid airport codes."
            elif "NO FLIGHT" in error_message.upper() or len(getattr(e, 'response', {}).get('data', [])) == 0:
                error_message = f"No flights found from {origin} to {destination} on {date}."
            
            return {
                "success": False,
                "error": error_message,
                "data": [],
                "count": 0,
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"An unexpected error occurred: {str(e)}",
                "data": [],
                "count": 0,
            }
    
    def format_flight_results(self, search_results: dict[str, Any]) -> str:
        """Format flight search results into a human-readable string.
        
        Args:
            search_results: Dictionary returned by search_flights()
            
        Returns:
            str: Formatted string with flight options or error message
        """
        if not search_results.get("success"):
            return f"Search failed: {search_results.get('error', 'Unknown error')}"
        
        flights = search_results.get("data", [])
        if not flights:
            return "No flights found matching your criteria."
        
        formatted_lines = [f"Found {len(flights)} flight(s):\n"]
        
        for i, flight in enumerate(flights, 1):
            formatted_lines.append(self._format_single_flight(i, flight))
        
        return "\n".join(formatted_lines)
    
    def _format_single_flight(self, index: int, flight: dict) -> str:
        """Format a single flight offer into a readable string.
        
        Args:
            index: Flight number in the list (1-based)
            flight: Single flight offer from Amadeus API
            
        Returns:
            str: Formatted flight details
        """
        try:
            # Extract price information
            price = flight.get("price", {})
            total_price = price.get("total", "N/A")
            currency = price.get("currency", "USD")
            
            # Get the first itinerary (outbound flight)
            itineraries = flight.get("itineraries", [])
            if not itineraries:
                return f"Flight {index}: Unable to parse flight details"
            
            itinerary = itineraries[0]
            segments = itinerary.get("segments", [])
            
            if not segments:
                return f"Flight {index}: No segment information available"
            
            # For direct flights, there's only one segment
            # For connecting flights, we show the first and last segment
            first_segment = segments[0]
            last_segment = segments[-1]
            
            # Extract departure info
            departure = first_segment.get("departure", {})
            departure_airport = departure.get("iataCode", "???")
            departure_time = departure.get("at", "")
            
            # Extract arrival info
            arrival = last_segment.get("arrival", {})
            arrival_airport = arrival.get("iataCode", "???")
            arrival_time = arrival.get("at", "")
            
            # Format times for display
            dep_time_formatted = self._format_datetime(departure_time)
            arr_time_formatted = self._format_datetime(arrival_time)
            
            # Get carrier info
            carrier_code = first_segment.get("carrierCode", "??")
            flight_number = first_segment.get("number", "???")
            
            # Get duration
            duration = itinerary.get("duration", "")
            duration_formatted = self._format_duration(duration)
            
            # Build the formatted string
            stops_text = "Direct" if len(segments) == 1 else f"{len(segments) - 1} stop(s)"
            
            flight_info = (
                f"\n**Flight {index}:** {carrier_code}{flight_number}\n"
                f"  Route: {departure_airport} → {arrival_airport}\n"
                f"  Departure: {dep_time_formatted}\n"
                f"  Arrival: {arr_time_formatted}\n"
                f"  Duration: {duration_formatted}\n"
                f"  Type: {stops_text}\n"
                f"  Price: {currency} {total_price}\n"
            )
            
            return flight_info
            
        except Exception as e:
            return f"Flight {index}: Error formatting flight details - {str(e)}"
    
    def _format_datetime(self, iso_datetime: str) -> str:
        """Format an ISO datetime string for display.
        
        Args:
            iso_datetime: ISO format datetime string (e.g., '2026-03-15T14:30:00')
            
        Returns:
            str: Formatted datetime (e.g., 'Mar 15, 2026 at 2:30 PM')
        """
        if not iso_datetime:
            return "N/A"
        
        try:
            dt = datetime.fromisoformat(iso_datetime.replace("Z", "+00:00"))
            return dt.strftime("%b %d, %Y at %I:%M %p")
        except ValueError:
            return iso_datetime
    
    def _format_duration(self, iso_duration: str) -> str:
        """Format an ISO 8601 duration string for display.
        
        Args:
            iso_duration: ISO 8601 duration (e.g., 'PT5H30M')
            
        Returns:
            str: Human-readable duration (e.g., '5h 30m')
        """
        if not iso_duration:
            return "N/A"
        
        # Parse ISO 8601 duration format (e.g., PT5H30M)
        duration = iso_duration.replace("PT", "")
        
        hours = 0
        minutes = 0
        
        if "H" in duration:
            parts = duration.split("H")
            hours = int(parts[0])
            duration = parts[1] if len(parts) > 1 else ""
        
        if "M" in duration:
            minutes = int(duration.replace("M", ""))
        
        if hours and minutes:
            return f"{hours}h {minutes}m"
        elif hours:
            return f"{hours}h"
        elif minutes:
            return f"{minutes}m"
        else:
            return "N/A"
    
    def get_flight_by_index(
        self,
        search_results: dict[str, Any],
        index: int
    ) -> Optional[dict]:
        """Get a specific flight from search results by its index.
        
        Args:
            search_results: Dictionary returned by search_flights()
            index: 1-based index of the flight to retrieve
            
        Returns:
            dict: The flight offer dict, or None if not found
        """
        if not search_results.get("success"):
            return None
        
        flights = search_results.get("data", [])
        if 1 <= index <= len(flights):
            return flights[index - 1]
        
        return None


# Global service instance (lazy initialization)
_amadeus_service: Optional[AmadeusService] = None


def get_amadeus_service() -> AmadeusService:
    """Get or create the global AmadeusService instance.
    
    Returns:
        AmadeusService: The initialized Amadeus service
        
    Raises:
        ValueError: If Amadeus credentials are not configured
    """
    global _amadeus_service
    if _amadeus_service is None:
        _amadeus_service = AmadeusService()
    return _amadeus_service

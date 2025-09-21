from google.adk.agents import Agent
import google.auth
import vertexai
from vertexai.generative_models import GenerativeModel
import os
import requests
import json

API_ENDPOINT = "https://places.googleapis.com/v1/places:searchText"
API_KEY = os.environ.get("GOOGLE_PLACES_API_KEY")
creds, project_id = google.auth.default()

# ---------- Tools ----------

def parse_query(prompt: str):
    try:
        """
        Parses user prompt into query

        Args:
            prompt (str): User prompt

        Returns:
            json object: Parsed query
        """
        vertexai.init(project=os.getenv("GOOGLE_CLOUD_PROJECT", project_id),location=os.getenv("GOOGLE_CLOUD_LOCATION"), credentials=creds)
        model = GenerativeModel("gemini-2.5-flash")
        llm_prompt = f"""
        Extract the following parameters from the user's prompt and return them as a json object
            - origin (string)
            - locations (list of string)
            - duration (e.g. "3 days", "2 weeks", etc.)
            - themes or interests (e.g. "adventure", "heritage", "nightlife", "sea beach", "mountain", "pilgrimage", etc. themes can be more than one)
            - mode (preferred means of transport, esp. if there is a choice like flight or train for long distance)
            - budget (e.g. "₹ 15000")
            - notes (additional info like 5 star hotel, seaside, vegan diet, etc. or anything you find important and need to be noted)
        If a parameter is not mentioned, it can be null.

        User request: {prompt}
        """
        response = model.generate_content(llm_prompt)
        parsed_query = json.loads(response.text)
        return  parsed_query
    except json.JSONDecodeError as e:
        return {"message": response.text}
    except Exception as e:
        return {"error": str(e)}


def fetch_places(query: str, location_bias: dict, max_result_count: int=5):
    """
    Fetches data 

    Args:
        query: details about what is to be fetched
        location_bias (dict): Must follow the format: { circle: { centre: { latitude:float, longitude: float }, radius: float } }
        max_result_count (int): Max no. of items

    Returns:
        fetched data
    """

    request_body = {
        'textQuery': query,
        'locationBias': location_bias,
        'maxResultCount': max_result_count
    }
    FIELD_MASK = "places.displayName,places.formattedAddress,places.rating,places.types,places.editorialSummary,places.priceLevel,places.websiteUri,places.photos,places.location"
    request_header = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": API_KEY,
        "X-Goog-FieldMask": FIELD_MASK
    }
    try:
        response = requests.post(API_ENDPOINT, headers=request_header, data=json.dumps(request_body))
        response.raise_for_status()

        data = response.json()
        places = data.get('places', [])
        
        # Format the places for a cleaner output
        formatted_places = []
        for place in places:
            formatted_places.append({
                "name": place.get("displayName", {}).get("text"),
                "address": place.get("formattedAddress"),
                "rating": place.get("rating"),
                "types": place.get("types"),
                "editorial_summary": place.get("editorialSummary", {}).get("text"),
                "price_level": place.get("priceLevel"),
                "website": place.get("websiteUri")
            })

        return formatted_places
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}
    except json.JSONDecodeError as e:
        return {"message": response.text}
    except Exception as e:
        return {"error": str(e)}


# ---------- Agent ----------
root_agent = Agent(
    model='gemini-2.5-flash',
    name='root_agent',
    description='Generates trip itinerary based on the user prompt',
    instruction="""
            You are a trip-planning agent.
            - Use the `parse_query` tool to fetch information about places, hotels, and activities.
            - Use the `fetch_places` to fetch results based on the locations in the parsed query.
            - Organize results into multi-day itineraries.
            - Calculate travel fares based on location timing and mode of transports available from map data.
            - Consider budget constraints and fun activities.
            """,
    tools = [parse_query, fetch_places]
)

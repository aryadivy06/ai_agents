import os
import json
import time

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError
from google import genai


# ============================================================
# 1. Pydantic Models
# ============================================================

class Traveler(BaseModel):
    name: str
    age: int


class TravelPlan(BaseModel):
    destination: str
    days: int = Field(ge=1)
    budget: float = Field(ge=1000)
    activities: list[str]
    traveler: Traveler
    hotel: str | None = None
    currency: str = "INR"


# ============================================================
# 2. Load Environment Variables
# ============================================================

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError(
        "GEMINI_API_KEY is not set. "
        "Please add it to your .env file."
    )


# ============================================================
# 3. Create Gemini Client
# ============================================================

client = genai.Client(api_key=api_key)


# ============================================================
# 4. Get User Prompt
# ============================================================

prompt = input("Enter your travel request: ").strip()

if not prompt:
    print("❌ Prompt cannot be empty.")
    exit()


# ============================================================
# 5. Tell Gemini Exactly What We Want
# ============================================================

structured_prompt = f"""
You are a travel planning assistant.

Create a travel plan based on the user's request.

Return ONLY valid JSON.
Do not add markdown.
Do not add explanations outside the JSON.

The JSON must contain:

- destination: string
- days: integer >= 1
- budget: number >= 1000
- activities: list of strings
- traveler: object containing:
    - name: string
    - age: integer
- hotel: string or null
- currency: string

User request:
{prompt}
"""


# ============================================================
# 6. Function to Generate Travel Plan
# ============================================================

def generate_travel_plan(max_retries=3):

    for attempt in range(1, max_retries + 1):

        print(f"\n🔄 Attempt {attempt}/{max_retries}")

        try:

            # ------------------------------------------------
            # Call Gemini
            # ------------------------------------------------

            response = client.models.generate_content(
                model="gemini-3.5-flash",
                contents=structured_prompt
            )

            # ------------------------------------------------
            # Check if Gemini returned anything
            # ------------------------------------------------

            if not response.text:
                raise ValueError("Gemini returned an empty response.")

            response_text = response.text.strip()

            print("\nRaw LLM response:")
            print(response_text)

            # ------------------------------------------------
            # Parse JSON
            # ------------------------------------------------

            try:

                json_data = json.loads(response_text)

            except json.JSONDecodeError as e:

                print("\n❌ Invalid JSON returned by Gemini.")
                print("JSON error:", e)

                if attempt < max_retries:

                    print("🔁 Retrying...")

                    time.sleep(2)

                    continue

                return None

            # ------------------------------------------------
            # Validate JSON using Pydantic
            # ------------------------------------------------

            try:

                plan = TravelPlan.model_validate(json_data)

                print("\n✅ Travel plan validated successfully!")

                return plan

            except ValidationError as e:

                print("\n❌ Pydantic validation failed.")
                print(e)

                if attempt < max_retries:

                    print("🔁 Retrying with corrected request...")

                    time.sleep(2)

                    continue

                return None

        # ----------------------------------------------------
        # API / Connection / Gemini Errors
        # ----------------------------------------------------

        except Exception as e:

            print("\n❌ Gemini/API error occurred.")
            print("Error:", e)

            if attempt < max_retries:

                print("🔁 Retrying...")

                time.sleep(2)

            else:

                print("\n❌ Maximum retry attempts reached.")
                return None


# ============================================================
# 7. Generate Plan
# ============================================================

plan = generate_travel_plan()


# ============================================================
# 8. Use the Validated TravelPlan
# ============================================================

if plan:

    print("\n" + "=" * 40)
    print("        TRAVEL PLAN")
    print("=" * 40)

    print(f"Destination : {plan.destination}")
    print(f"Days        : {plan.days}")
    print(f"Budget      : ₹{plan.budget}")
    print(f"Currency    : {plan.currency}")

    print("\nActivities:")

    for activity in plan.activities:
        print(f"- {activity}")

    print("\nTraveler:")
    print(f"Name        : {plan.traveler.name}")
    print(f"Age         : {plan.traveler.age}")

    print(f"\nHotel       : {plan.hotel}")

    # --------------------------------------------------------
    # Calculate something using Python
    # --------------------------------------------------------

    daily_budget = plan.budget / plan.days

    print(f"\nDaily Budget: ₹{daily_budget:.2f}")

    # --------------------------------------------------------
    # Convert TravelPlan back to JSON
    # --------------------------------------------------------

    print("\nJSON representation:")

    print(plan.model_dump_json(indent=2))

else:

    print("\n❌ Could not generate a valid travel plan.")

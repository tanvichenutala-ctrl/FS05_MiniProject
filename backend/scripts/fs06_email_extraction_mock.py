import json
from pydantic import BaseModel, ValidationError


class EmailExtraction(BaseModel):
    name: str | None
    company: str | None
    intent: str


sample_emails = [
    "Hi, I am Maya Shah from Northstar Design. Please help me reset my account password.",
    "Hello support, this is Arjun Mehta at Blue Pine Logistics. I need access to the shipment dashboard.",
    "I am Leena Rao from Cedar Grove Clinic. Could someone explain the latest invoice?",
    "This is Omar Khan at Bright Path Education. Our office printer is not connecting.",
    "Hi, my name is Nina Das from Silverline Foods. Please update the email address on our training account.",
]

# These fixed examples simulate model responses.
# They are not responses from Anthropic, OpenAI, or another LLM.
mock_responses = [
    {"name": "Maya Shah", "company": "Northstar Design", "intent": "Reset account password"},
    {"name": "Arjun Mehta", "company": "Blue Pine Logistics", "intent": "Request dashboard access"},
    {"name": "Leena Rao", "company": "Cedar Grove Clinic", "intent": "Ask about an invoice"},
    {"name": "Omar Khan", "company": "Bright Path Education", "intent": "Troubleshoot office printer connection"},
    {"name": "Nina Das", "company": "Silverline Foods", "intent": "Update training account email address"},
]


for index, (email, mock_result) in enumerate(zip(sample_emails, mock_responses), start=1):
    # Validate each simulated response against the Pydantic schema.
    result = EmailExtraction(**mock_result)
    print(f"\nSample {index}")
    print("Email:", email)
    print("Validated extraction:", json.dumps(result.model_dump(), indent=2))


print("\nInvalid-output check")
try:
    # The required "intent" field is intentionally missing.
    EmailExtraction(name="Test Person", company="Example Company")
except ValidationError as error:
    print("Invalid output rejected by Pydantic:")
    print(error)


print("\nMock only: no model API request was made, and no UI streaming was tested.")

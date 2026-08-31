import boto3
import base64
import json
from app.core.config import settings


def get_bedrock_client():
    return boto3.client("bedrock-runtime", region_name=settings.AWS_REGION)


def get_s3_client():
    return boto3.client("s3", region_name=settings.AWS_REGION)


def analyze_plant_image(image_key: str) -> dict:
    """Analyze a plant image using Claude Vision"""

    # Download image directly from S3
    s3 = get_s3_client()
    response = s3.get_object(Bucket=settings.S3_BUCKET_NAME, Key=image_key)
    image_bytes = response["Body"].read()
    image_data = base64.b64encode(image_bytes).decode("utf-8")

    # Get content type from S3 metadata
    content_type = response.get("ContentType", "image/jpeg")

    # Ensure it's a valid type for Claude
    valid_types = ["image/jpeg", "image/png", "image/gif", "image/webp"]
    if content_type not in valid_types:
        content_type = "image/jpeg"

    client = get_bedrock_client()

    # Prompt
    prompt = """You are a plant health expert. Analyze this plant image.

    Respond in this exact JSON format:
    {
        "plant_type": "Common name (Scientific name if known)",
        "health_score": 0-100,
        "health_status": "healthy|mild_issues|moderate_issues|severe_issues|critical",
        "issues": ["Issue 1", "Issue 2"],
        "recommendations": ["Actionable tip 1", "Actionable tip 2"],
        "summary": "Brief 1-2 sentence assessment."
    }

    SCORING METHOD - start at 100 and subtract for each issue observed:

    Leaf color:
    - 1-2 yellowing older/lower leaves (natural aging): -3 to -5
    - Widespread interveinal yellowing (nutrient deficiency): -10 to -15
    - Overall pale or yellowed foliage: -15 to -20

    Dead tissue:
    - Brown leaf tips only: -5 to -8
    - Brown leaf margins: -8 to -12
    - Large dead patches or more than 25% dead leaves: -15 to -25

    Wilting:
    - Slight drooping: -5 to -10
    - Pronounced wilting across the plant: -15 to -25
    - Collapsed, limp stems: -30

    Pests:
    - Indirect signs only (stippling, webbing, sticky residue): -10 to -15
    - Visible pests in one area: -15 to -25
    - Heavy infestation: -30 to -50

    Disease:
    - A few isolated leaf spots: -8 to -12
    - Spreading lesions or mildew coverage: -15 to -30
    - Rot (mushy, blackened stems or base): -40

    Growth and structure:
    - Leggy, stretched growth from low light: -5 to -10
    - Sparse foliage or heavy leaf drop: -10 to -20
    - Minor mechanical damage (torn leaves): -3 to -5

    HARD CAPS (override the subtraction total):
    - Visible rot or heavy pest infestation: final score must be 25 or below
    - Spreading disease or majority of foliage affected: 49 or below

    RULES:
    - Derive health_status from the final score: 90-100 healthy, 75-89 mild_issues,
      50-74 moderate_issues, 25-49 severe_issues, 0-24 critical
    - Judge against the species' NORMAL appearance. Variegation, colored leaf
      undersides, and naturally trailing or drooping habits are NOT issues.
    - Only score what is visible in the image. Never invent problems.
    - If the image is blurry or the plant is only partially visible, note this in
      the summary and assess only what you can see.

    Guidelines:
    - Issues: Be specific but brief (e.g., "Yellow lower leaves", "Brown leaf tips")
    - Recommendations: Include specifics like quantities, but no frequency info (e.g., "Apply balanced 10-10-10 fertilizer diluted to half strength")
    - Summary: 1-2 sentences max"""

    response = client.invoke_model(
        modelId="anthropic.claude-sonnet-4-6",
        contentType="application/json",
        accept="application/json",
        body=json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1024,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": content_type,
                                    "data": image_data,
                                },
                            },
                            {"type": "text", "text": prompt},
                        ],
                    }
                ],
            }
        ),
    )

    result = json.loads(response["body"].read())
    text_response = result["content"][0]["text"]

    # Parse the JSON from Claude's response
    try:
        start = text_response.find("{")
        end = text_response.rfind("}") + 1
        analysis = json.loads(text_response[start:end])
    except Exception:
        analysis = {
            "plant_type": "Unknown",
            "health_score": 50,
            "health_status": "unknown",
            "issues": ["Could not analyze image"],
            "recommendations": ["Please try again with a clearer image"],
            "summary": text_response,
        }

    return analysis

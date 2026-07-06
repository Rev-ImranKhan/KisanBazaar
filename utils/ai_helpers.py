import os
from groq import Groq

def get_groq_client():
    api_key = os.environ.get('GROQ_API_KEY')
    if not api_key:
        return None
    return Groq(api_key=api_key)


def get_ai_chatbot_response(user_message, context_data):
    """AI Chatbot using Groq - answers farming/crop questions"""
    client = get_groq_client()
    if not client:
        return "AI service not available. Please configure GROQ_API_KEY."

    system_prompt = f"""You are KisanBot, a helpful AI assistant for KisanBazaar - an Indian agricultural marketplace.
You help farmers and buyers with crop information, pricing, and buying/selling queries.
Always respond in simple English or Hinglish (mix of Hindi and English).
Be friendly and helpful.

Current platform data:
{context_data}

Answer questions about:
- Crop prices and market rates
- How to buy/sell on KisanBazaar
- Crop quality tips
- Best deals available
- General farming advice

Keep responses short (2-4 sentences max). Be friendly and practical."""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            max_tokens=200,
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        return "Sorry, AI is temporarily unavailable. Please try again!"


def get_price_suggestion(crop_name, category, city, mandi_rates):
    """AI suggests fair price range for a crop"""
    client = get_groq_client()
    if not client:
        return None

    mandi_info = ""
    if mandi_rates:
        mandi_info = f"Current mandi rates: " + ", ".join([f"{r.crop_name} in {r.city}: Rs.{r.rate_per_kg}/kg" for r in mandi_rates[:5]])

    prompt = f"""A farmer wants to sell {crop_name} (category: {category}) in {city}, India.
{mandi_info}

Suggest a fair price range per kg in Indian Rupees.
Reply ONLY in this exact format: MIN_PRICE-MAX_PRICE
Example: 25-35
Just the numbers with hyphen, nothing else."""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=20,
            temperature=0.3
        )
        result = response.choices[0].message.content.strip()
        if '-' in result:
            parts = result.split('-')
            return {'min': float(parts[0].strip()), 'max': float(parts[1].strip())}
    except:
        pass
    return None

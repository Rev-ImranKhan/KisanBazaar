# 🌾 KisanBazaar — Direct Farmer-to-Buyer Marketplace

> An AI-enhanced marketplace eliminating middlemen, connecting farmers directly with buyers for fair pricing.
>
> **🔗 Live Demo:** 	https://kisanbazaar-rgnx.onrender.com  
**📂 GitHub:**  (https://github.com/Rev-ImranKhan/KisanBazaar)

## 🎯 Overview

KisanBazaar solves a critical problem in Indian agriculture — farmers often lose 
significant income to middlemen when selling their produce. This platform enables 
farmers to list crops directly, negotiate prices with buyers, track live mandi rates, 
and manage transportation — all backed by an AI chatbot for instant assistance.

## ✨ Key Features

| Feature | Description |
|---|---|
| 💬 Price Negotiation System | Direct buyer-farmer negotiation on crop pricing, no middlemen |
| 📊 Live Mandi Rate Chart | 7-day historical mandi price trends for informed selling decisions |
| 🤖 AI Chatbot (KisanBot) | Groq-powered assistant answering farmer queries in real time |
| 🚛 Transportation Booking | In-app booking for produce transport from farm to buyer |
| 🌦️ Weather Widget | Live weather updates to help farmers plan harvesting and transport |
| 🔐 OTP-based Authentication | Secure login via Gmail SMTP OTP verification |

## 🧠 AI/GenAI Architecture

| Component | Role |
|---|---|
| **Groq API (KisanBot)** | Conversational AI assistant for farmer queries and platform guidance |
| **Mandi Rate Analytics** | Aggregates and visualizes live market price data |
| **Gmail SMTP** | Secure OTP-based authentication for user verification |

## 🛠️ Tech Stack

**Backend:** Python, Flask, SQLite  
**Frontend:** HTML, CSS, JavaScript  
**AI:** Groq API  
**Auth:** Gmail SMTP (OTP-based)

## 📂 Project Structure
kisanbazaar/
├── app.py                 # Main Flask application
├── config.py              # App configuration
├── extensions.py          # Flask extensions setup
├── models/                # Database models (user, crop, order)
├── routes/                # Route handlers (auth, admin, buyer, farmer)
├── utils/                 # Helper functions (email, AI helpers)
├── templates/             # Jinja2 HTML templates
└── static/                # CSS, JS, and uploaded images

## 🚀 Getting Started

### 1. Install Dependencies
```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

### 2. Configure Environment
Create a `.env` file in the root directory with:
SECRET_KEY=your_secret_key_here
GROQ_API_KEY=your_groq_key_here
MAIL_USERNAME=your_gmail@gmail.com
MAIL_PASSWORD=your_app_password

### 3. Run the App
```bash
python app.py
```
Visit: http://localhost:5000

## 📌 Roadmap / Future Improvements

- [ ] Payment gateway integration for direct in-app transactions
- [ ] Multilingual support for regional farmers
- [ ] SMS-based OTP as an alternative to email

## 👤 About the Developer

Built by **Imran Khan** — BCA final-year student specializing in **Applied AI Engineering** 
and **Generative AI solution development**, focused on building AI products that solve 
real-world problems for underserved communities.

📫 Open to **AI Solution Developer** / **Applied AI Engineer** roles.  
🔗 [GitHub](https://github.com/Rev-ImranKhan)

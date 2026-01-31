# Trading Signals SaaS – Demo Prototype

This project is a **demo SaaS-style trading signals application** built for academic/exam purposes. It demonstrates **backend access control, caching, authentication, and API design**, along with a simple React frontend to consume the APIs.

> ⚠️ **Note:** This is a prototype meant for demonstration and evaluation, not a production-ready trading platform.

---

## 📌 Project Overview

The application provides **stock/trading signals** with two types of users:

* **Free users** → Can see limited signals
* **Paid users** → Can see all signals

Key goals of the project:

* Demonstrate FastAPI backend architecture
* Use Redis for caching
* Show SaaS-style access control (free vs paid)
* Integrate frontend with backend APIs

---

## 🧩 Tech Stack

### Backend

* **FastAPI** – REST API framework
* **SQLite** – Local database (for demo)
* **SQLAlchemy** – ORM
* **Redis** – Caching layer
* **JWT** – Authentication

### Frontend

* **React.js**
* **Axios** – API calls

---

## ⚙️ Features Implemented

* User authentication (JWT-based)
* Free vs Paid user logic (`is_paid` flag)
* Trading signals API
* Redis caching with TTL (5 minutes)
* Signal statistics endpoint
* Clear separation of routes and services

---

## 💳 Stripe Integration – Why It Is NOT Implemented

Stripe payment integration was **planned**, but intentionally **not completed** due to the following valid reasons:

* Stripe is **invite-only in India**
* Requires business verification and work email
* Approval process takes time
* Not feasible within exam time limits

### Current Approach (Demo Logic)

* User payment status is handled using a boolean flag:

  ```python
  user.is_paid = True / False
  ```
* Backend access control is implemented based on this flag

👉 **This demonstrates the core SaaS logic without relying on external payment gateways.**

---

## 🚀 Deployment – Why It Is NOT Done

Deployment was skipped due to:

* Limited exam timeline
* Focus on core functionality and demo
* Local execution is sufficient for evaluation

> Deployment (Docker / Cloud) is considered **future scope**.

---

## ▶️ How to Start the Backend (FastAPI)

### 1️⃣ Create virtual environment (optional but recommended)

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

### 2️⃣ Install dependencies

```bash
pip install -r requirements.txt
```

### 3️⃣ Start Redis server

Make sure Redis is running locally:

```bash
redis-server
```

Test Redis:

```bash
redis-cli ping
# Should return: PONG
```

### 4️⃣ Run FastAPI server

```bash
uvicorn app.main:app --reload
```

Backend will run at:

```
http://127.0.0.1:8000
```

Swagger API Docs:

```
http://127.0.0.1:8000/docs
```

---

## ▶️ How to Start the Frontend (React)

### 1️⃣ Go to frontend folder

```bash
cd frontend
```

### 2️⃣ Install dependencies

```bash
npm install
```

### 3️⃣ Start React app

```bash
npm start
```

Frontend will run at:

```
http://localhost:3000
```

---


### Authentication

* Login & token-based access using JWT

---

## 🧪 Testing

* APIs tested using **Swagger UI** and **Postman**
* Redis caching verified using TTL behavior
* Access control tested using free vs paid users

---

## 🔮 Future Scope

* Complete Stripe payment integration
* Role-based admin panel
* Deployment on AWS / Render
* Real trading API integration (Zerodha, Upstox, etc.)
* WebSocket-based live signals

---

## 📌 Disclaimer

This project is:

* A **demo prototype**
* Built for **learning and academic evaluation**
* Does **not provide real financial advice**

---

## ✅ Final Note

Even without Stripe, deployment, or GitHub hosting, this project successfully demonstrates:

* Backend engineering concepts
* SaaS access control
* API design and caching

---

**Author:** Jayswal Kunj

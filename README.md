# CivicFix AI — Turn Public Complaints Into Action
> **Intelligent Public Grievance Redressal and Municipal Operations Platform**

CivicFix AI is a complete, full-stack, responsive, and bilingual (English & Kannada) web application designed to empower citizens to report public civic problems—such as broken roads/potholes, overflowing garbage containers, non-functioning streetlights, and leaking drinking water pipes—and enable municipal crews to triage, dispatch, and verify repairs efficiently.

---

## 🏛️ Phase 2: Citizen Reporting, Authentication & Complaint Tracking

### 1. Citizen Registration & Authentication
- **Secure Registration**: Full name, email address, password, and confirm password with friendly validation.
- **Secure Authentication**: JWT token authentication with bcrypt password hashing; duplicate email prevention.
- **Privacy Protection**: Citizen complaint records are strictly private to the reporting citizen; unauthorized access by other citizens is blocked (HTTP 403 Forbidden).
- **Navigation Menu**: Simple navigation (`Home`, `Report a Problem`, `My Complaints`, `Problems Near Me`, `Profile`, `Logout`).

### 2. Citizen Home Page
- **Hero Greeting**: *"Welcome to CivicFix AI — See a problem in your area? Let us know."*
- **3 Primary Large Actions**:
  - `Report a Problem` (Guided Wizard)
  - `Track My Complaints` (Status & Milestones)
  - `View Problems Near Me` (Interactive Map)
- **Live Complaint Statistics**: Real numbers loaded dynamically from `/api/dashboard/my-summary`:
  - Total Complaints
  - Pending Complaints
  - Resolved Complaints
- **Recent Complaints & Helpful Empty State**: Displays latest submissions or guides citizens to submit their first issue.

### 3. Guided 5-Step Complaint Reporting Wizard
- **Step 1 (Choose Problem)**: Large visual cards for `Broken Road / Pothole`, `Garbage Problem`, `Streetlight Not Working`, `Water Leakage`, and `Other Problem`.
- **Step 2 (Upload a Photograph)**:
  - Take a Photo (camera capture on mobile devices) or Choose Photo from Gallery.
  - Accepts `JPG`, `JPEG`, `PNG`, and `WebP`.
  - Frontend and backend validation enforcing a 5 MB maximum file size limit.
  - Real image content verification using Pillow (detects corrupted or spoofed files).
  - Preview, replace, or remove photo before submission.
- **Step 3 (Select the Location)**:
  - "Use My Current Location" GPS button (requested only upon citizen click).
  - Leaflet + OpenStreetMap interactive map with a draggable pin.
  - **Manual Address Entry**: Directly editable street name/address for location selection without GPS.
  - Graceful handling of denied geolocation permissions.
- **Step 4 (Describe the Problem)**:
  - Simple textarea labelled *"What is wrong here?"* (optional description, max 500 characters).
  - Quick clickable real-world examples:
    - *"There is a large pothole near the bus stop."*
    - *"Garbage has not been collected for three days."*
    - *"The streetlight near our road is not working."*
    - *"Water is leaking from a pipe near the footpath."*
  - Optional voice-to-text recording.
- **Step 5 (Review and Submit)**:
  - Summary of category, photo, location, and description.
  - "Go Back and Edit" and "Submit Complaint" actions.
  - Submission lock prevents duplicate concurrent requests.
  - Preserves entered form data if backend reports an error.
  - **Success Screen**: Displays *"Your complaint has been submitted successfully!"* along with the real tracking ID (e.g. `CF-2026-XXXXXX`), and action buttons: `View My Complaint` and `Back to Home`.

### 4. Complaint History & Visual Timeline Tracking
- **My Complaints Page**:
  - Filter pills: `All`, `Submitted`, `In Progress`, `Resolved`.
  - Complaint cards showing public tracking ID, category, thumbnail, location summary, submission date, and status badge.
- **Complaint Details Page (`TrackComplaintPage`)**:
  - **Visual 5-Stage Lifecycle Timeline**:
    1. `Complaint Submitted`
    2. `Under Review`
    3. `Assigned to Department`
    4. `Work in Progress`
    5. `Resolved`
  - Strictly reflects recorded database events (`complaint_status_history`). Future stages are never marked as completed prematurely.
  - Shows exact timestamps and officer status comments.

### 5. View Problems Near Me
- Leaflet map displaying public complaints with distinct colors and icons:
  - 🛣️ Potholes / Roads (`#f59e0b` Amber)
  - 🗑️ Garbage (`#10b981` Emerald)
  - 💡 Streetlights (`#eab308` Yellow)
  - 💧 Water Leaks (`#3b82f6` Blue)
  - ⚠️ Other Issues (`#8b5cf6` Purple)
- Clear interactive Map Legend.
- Map marker popups showing Complaint ID, Category, Approximate Location, Status, Date, and a link to view full details.
- Privacy-safe: never exposes reporter names or private contact metadata.

---

## 🏢 Phase 3: Municipal Staff and Admin Dashboard

### 1. User Roles & Permission Enforcement (RBAC)
- **Role-Based Access Control**:
  - `citizen`: Can report problems and track their own submissions. Blocked from staff/admin endpoints (HTTP 403).
  - `staff`: Can view and manage complaints assigned to them or their department. Blocked from managing unrelated departments without permission (HTTP 403).
  - `admin`: Global authority to manage all complaints, users, staff assignments, departments, priority formula weights, and audit logs.
- **Account Security**: Users cannot elevate their own role through profile updates. Only administrators can assign roles or departments.

### 2. Municipal Staff Operations Portal (`StaffDashboardPage`)
- **Real Database KPI Statistics**:
  - Total assigned complaints
  - New complaints awaiting review (`submitted`, `under_review`)
  - High-priority complaints (`Critical`, `High`)
  - Complaints in progress
  - Resolved complaints
  - Overdue complaints (SLA deadline tracking)
- **Navigation Tabs**:
  - `Dashboard`: Operations overview, overdue alerts, and urgent review queue.
  - `Manage Complaints`: Searchable, filterable complaint table with pagination, sorting by submission date, priority, or status.
  - `Map View`: Interactive Leaflet work order map with category and status filters.
  - `My Assigned Work`: Complaints assigned specifically to the logged-in staff member.
  - `Profile`: View and edit staff details (name, phone, department).
  - `Logout`: Secure session termination.
- **Complaint Details Modal & Action Center**:
  - Original citizen photograph & interactive mini location map marker.
  - Status history timeline showing actor, timestamp, previous status, and notes.
  - Quick status actions: *Under Review*, *In Progress*, *Resolved*.
  - Department and staff assignment with custom SLA due date.
  - Internal staff notes.
  - Rule-based priority explanation & manual priority calibration with recorded reason.
  - After-repair photograph upload with automated repair verification.

### 3. Municipal Administrator Console (`AdminDashboardPage`)
- **Citywide Analytics & Reports**:
  - Real-time complaints by category, lifecycle status, priority level, and recurring hotspots.
  - 7-day complaint reporting vs resolution velocity trends.
  - Date-range filtering across all charts and metrics.
  - Sanitized CSV data export respecting privacy policies (omits passwords, tokens, and citizen private numbers).
- **Department Management**:
  - View all departments (Roads, Solid Waste, Streetlight, Water Supply, Administration).
  - Create new departments with custom codes and contact emails.
  - Edit department details or deactivate departments safely.
- **User & Staff Management**:
  - Searchable list of all registered accounts (Citizens, Staff, Admins).
  - Register new municipal officer accounts with assigned departments.
  - Activate or deactivate accounts safely (with self-deactivation protection for admins).
  - Reassign staff members across departments.
- **Priority Weights Calibration**:
  - Mathematical sliders for Severity ($W_1$), Safety Risk ($W_2$), and Community Impact ($W_3$).
  - Enforces $\sum W = 1.0$ and triggers live recalculation across all open city complaints.
- **Immutable Audit Trail**:
  - Full audit logging of status changes, assignments, department modifications, user status changes, and priority calibrations with timestamps.

---

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS, Lucide Icons, Leaflet, Recharts, Canvas Confetti |
| **Backend** | Python 3.10+, FastAPI, Uvicorn, SQLAlchemy, Pydantic v2 |
| **Database** | PostgreSQL with zero-config SQLite development fallback |
| **Migrations** | Alembic |
| **Authentication** | JWT (JSON Web Tokens) with passlib / bcrypt |
| **Image Processing** | Pillow (PIL), OpenCV headless |
| **Testing** | Pytest, HTTPX / FastAPI TestClient (35 automated test scenarios) |

---

## 🤖 Phase 4: AI Image Detection & Computer Vision Classification

### 1. Selected Model & Computer Vision Approach
- **Engine**: `CivicVisionClassifierService` (`app/services/image_classifier.py`)
- **Architecture**: `CivicFix-HybridCV-EdgeColor` (v1.2.0)
- **Extensibility**: Inherits from `BaseImageClassifier` abstract interface. Supports pluggable deep-learning weights (ONNX / OpenCV DNN) via `CIVICFIX_CV_MODEL_PATH` without altering API contracts or frontend logic.
- **Why this approach?**:
  - Operates **100% locally** within the existing Python environment (`OpenCV`, `NumPy`, `Pillow`) without requiring heavy GPU clusters or external paid cloud APIs.
  - Extracts multi-modal visual descriptors:
    - **Pothole / Road Damage**: Edge density (`cv2.Canny`), dark cavity contours (`cv2.threshold`), asphalt texture entropy.
    - **Garbage / Waste Accumulation**: Chromatic variance (`std(H)` in HSV), saturation clustering (`S > 60, V > 60`), debris edges.
    - **Streetlight Issues**: Vertical gradient structures (`cv2.Sobel`), upper-frame brightness spikes (`V > 220`).
    - **Water Leakage**: Specular puddle reflection highlights, cyan/blue color masks.
    - **Other / Ambiguous**: Triggered when scores fall below calibrated thresholds, prompting manual citizen selection.

### 2. Supported Categories & Labels
| Category ID | English Label | Kannada Label | Key Visual Descriptors |
|---|---|---|---|
| `pothole` | Broken Road / Pothole | ರಸ್ತೆ ಗುಂಡಿ / ಹಾನಿಯಾದ ರಸ್ತೆ | Road surface cavities, asphalt roughness, cracks |
| `garbage` | Garbage Problem | ಕಸದ ರಾಶಿ / ಕಸದ ತೊಟ್ಟಿ | Multi-colored debris, saturated plastic packaging |
| `streetlight` | Streetlight Not Working | ಬೀದಿ ದೀಪ ಕೆಲಸ ಮಾಡುತ್ತಿಲ್ಲ | Utility pole geometry, overhead luminaire fixtures |
| `water_leak` | Water Pipe Leakage | ನೀರಿನ ಪೈಪ್ ಸೋರಿಕೆ | Surface pooling, specular reflections, wet runoff |
| `other` | Other Civic Issue | ಇತರ ಸಾರ್ವಜನಿಕ ಸಮಸ್ಯೆ | Ambiguous or general municipal infrastructure |

### 3. Image Quality Pre-Assessment
Every image is analyzed for clarity before processing:
- **Sharpness**: Laplacian variance (`cv2.Laplacian(gray, cv2.CV_64F).var()`). Images `< 70.0` are tagged as `"blurry"` with guidance: *"Hold camera steady."*
- **Luminance**: Grayscale mean brightness. Values `< 35` trigger `"low_light"` advice; values `> 235` trigger `"overexposed"` advice.

### 4. API Endpoints

#### `POST /api/ai/classify-image` (and alias `POST /ai/classify-image`)
- **Authentication**: Bearer JWT token required (`Authorization: Bearer <token>`).
- **Content-Type**: `multipart/form-data`
- **Parameters**: `file` (Image file: JPG, JPEG, PNG, or WebP up to 5 MB)
- **Security**: Validates magic bytes with Pillow, enforces strict size limits, sanitizes filenames, and never leaks internal file paths or stack traces.

**Sample Request**:
```bash
curl -X POST "http://localhost:8000/api/ai/classify-image" \
  -H "Authorization: Bearer <TOKEN>" \
  -F "file=@pothole_sample.jpg"
```

**Sample Response**:
```json
{
  "predicted_category": "pothole",
  "category_label_en": "Broken Road / Pothole",
  "category_label_kn": "ರಸ್ತೆ ಗುಂಡಿ / ಹಾನಿಯಾದ ರಸ್ತೆ",
  "confidence": 0.84,
  "detected_features": [
    "Surface asphalt depression",
    "High edge roughness",
    "Irregular road cavity"
  ],
  "image_quality": "good",
  "quality_score": 142.3,
  "quality_advice": null,
  "estimated_severity": 75.0,
  "estimated_safety_risk": 80.0,
  "suggested_description": "Damaged road surface with visible pothole creating driving hazard.",
  "is_actionable": true,
  "model_name": "CivicFix-HybridCV-EdgeColor",
  "model_version": "1.2.0",
  "limitations": "Model uses lightweight local computer-vision feature analysis. It provides advisory suggestions...",
  "image_url": "/api/complaints/images/classified_9a4f2b1c.jpg"
}
```

### 5. Citizen Workflow Integration
1. Citizen uploads or captures photo in Step 2 of the reporting wizard.
2. An interactive **"Analyze Photo"** action triggers real-time computer vision analysis with an animated loading state.
3. The UI presents:
   - Category suggestion with high/medium/low confidence badge.
   - Detected visual descriptor pills.
   - Image quality advice (if blurry or dark).
   - Prominent disclaimer that AI predictions are advisory suggestions.
4. **Authoritative Citizen Choice**:
   - Citizen can click **"Accept Suggestion"** to confirm the category.
   - Citizen can override at any time by tapping any category pill (`🛣️ Pothole`, `🗑️ Garbage`, `💡 Streetlight`, `💧 Water Leak`, `⚠️ Other`).
5. Database saves:
   - `ai_category`: The category detected by the model.
   - `ai_confidence`: Calibrated confidence score.
   - `ai_model`: Model identifier.
   - `ai_suggestion_accepted`: `true` if citizen accepted, `false` if citizen selected a different category.
   - `category`: Citizen's chosen category (always authoritative).

### 6. Limitations & Accuracy Roadmap
- **Current Limitations**:
  - Heuristic computer vision analyzes surface visual signals (edges, colors, contours); it may produce lower confidence on extreme close-ups, night shots without illumination, or unusual framing.
  - Complex multi-issue scenes (e.g. garbage floating in a flooded pothole) can trigger mixed scores.
- **How to Improve Classification Accuracy**:
  - Fine-tune a lightweight deep neural network (e.g., MobileNetV3 or YOLOv8-nano) on labeled municipal datasets:
    - Road Damage Dataset (RDD2022) for road fractures and potholes.
    - TACO (Trash Annotations in Context) for solid waste.
  - Export the model to ONNX format and specify `CIVICFIX_CV_MODEL_PATH=/path/to/model.onnx`. The service will automatically load the model via OpenCV DNN.

---

## 🚀 Setup and Run Instructions

### 1. Database Configuration (PostgreSQL / SQLite)
The backend connects to PostgreSQL via `DATABASE_URL` in `backend/.env`. If PostgreSQL is not running or unconfigured, it automatically falls back to local SQLite (`civicfix.db`).

To configure PostgreSQL:
```bash
# In backend/.env
DATABASE_URL="postgresql://postgres:your_password@localhost:5432/civicfix"
```

To run Alembic database migrations:
```bash
cd backend
.venv\Scripts\alembic.exe upgrade head
```

### 2. Backend Server

```bash
cd backend

# Activate virtual environment (Windows)
.venv\Scripts\activate

# Install requirements (if needed)
pip install -r requirements.txt

# Start FastAPI server on port 8000
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- API Base URL: `http://localhost:8000`
- Interactive Swagger UI: `http://localhost:8000/docs`
- ReDoc Documentation: `http://localhost:8000/redoc`

### 3. Frontend Web Application

```bash
cd frontend

# Install dependencies (if needed)
npm install

# Start Vite development server
npm run dev
```
- Web Application: `http://localhost:5173/`

### 4. Automated Testing

Run the full 43-scenario automated test suite verifying citizen workflows, RBAC authorization, staff operations, AI image classification, priority calculations, duplicate prevention, in-app notifications, and recurring issue analytics:

```bash
cd backend
.venv\Scripts\pytest.exe -v
```

To run the frontend production build verification:
```bash
cd frontend
npm run build
```

---

## 🚀 Phase 6: Advanced Features

### 1. Kannada & English Voice Reporting
- Integrated Web Speech Recognition supporting Kannada (`kn-IN`) and English (`en-IN`).
- Browser compatibility check with fallback message and continuous manual description typing.
- Live microphone state indicators (Listening, Converting, Success, Error).
- Non-continuous, citizen-triggered recording with permission rejection detection.
- Recognition accuracy note: transcript is placed directly into the editable description field allowing citizens to review and correct before submission.

### 2. Repair Evidence & Before/After Comparison
- Secure staff-only evidence upload (`POST /api/staff/complaints/{id}/repair-evidence`) with strict role-based authorization (citizens blocked with HTTP 403).
- Real image format, size, and Pillow byte-integrity verification.
- Optional resolution lock: evidence can be uploaded without prematurely closing a complaint (`mark_as_resolved=false`).
- Citizen tracking page (`TrackComplaintPage`) shows a side-by-side **Before (Citizen Photo)** and **After (Repaired Work)** comparison with AI consistency scores.

### 3. Real In-App Notifications
- Persistent database-backed notifications (`notifications` table).
- Isolated endpoints: `GET /api/notifications`, `GET /api/notifications/summary`, `PATCH /api/notifications/{id}/read`, and `POST /api/notifications/mark-all-read`.
- Citizens and staff can only access and modify their own notifications (HTTP 403 isolation).
- Real-time unread badge counter in the top navigation bar with auto-polling and dropdown preview.

### 4. Recurring Problem Analytics
- Real SQL-derived intelligence (`GET /api/analytics/recurring-issues`).
- Clustered spatial hotspots (GPS clusters with $\ge 2$ complaints).
- Reopened complaints counter tracking tickets reopened after being marked resolved.
- High-priority unresolved queue for rapid municipal escalation.
- Category-level average resolution time in hours.
- Interactive visualization cards integrated into the **Admin Intelligence Console**.


## 🔒 Phase 7: Security Audit, Deployment Guide & Production Architecture

### 1. Security Hardening
- **Authentication & Password Hashing**: Passwords are encrypted using modern `bcrypt` algorithms through Passlib. Plaintext credentials are never saved or returned in JSON responses.
- **JWT Secret Management**: Signature secrets are resolved through `SECRET_KEY` environment variables rather than hardcoded credentials. In production environments, generate via `openssl rand -hex 32`.
- **Server-Side Authorization (RBAC)**: All sensitive routes enforce server-side validation (`require_role(["staff", "admin"])`). Citizens cannot escalate roles via profile update endpoints (HTTP 400/403).
- **Data & Notification Isolation**: In-app notifications, private complaint details, and status notes enforce strict user-ownership checks (`user_id == current_user.id`).
- **File Upload Protection**: Upload endpoints enforce extension and image-content validation (`jpg`, `jpeg`, `png`, `webp`), a 5 MB limit, non-guessable filenames, and storage-provider error handling.
- **SQL Injection Prevention**: Built entirely with SQLAlchemy ORM using parameterized queries.

### 2. Deployment Architecture Recommendations

```
[ Citizens & Staff ]
        │
        ▼ (HTTPS)
[ Frontend (Vercel / Netlify / Render Static) ]
  • React 19 + TypeScript + Vite
  • VITE_API_URL pointing to Backend API
        │
        ▼ (HTTPS / REST API)
[ Backend (Render / Railway / Fly.io / AWS ECS) ]
  • Python 3.10 + FastAPI + Uvicorn
  • Environment variables: DATABASE_URL, SECRET_KEY, CORS_ORIGINS, IMAGE_STORAGE_PROVIDER
        │
        ├──▶ [ Cloudinary ] (Persistent complaint and repair photos)
        │
        └──▶ [ Managed PostgreSQL Database (Neon / Supabase / Render Postgres) ]
```

### 3. Step-by-Step Production Deployment

#### Backend Deployment (e.g. Render / Railway / Fly.io)
1. **Repository**: Link your CivicFix AI GitHub repository.
2. **Root Directory**: `backend`
3. **Environment**: Python 3.10+
4. **Build Command**: `pip install -r requirements.txt`
5. **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1`
6. **Required Environment Variables**:
   * `DATABASE_URL`: Use the PostgreSQL Internal Database URL from Render.
   * `SECRET_KEY`: Long, random 64-character secret key.
   * `CORS_ORIGINS`: `https://civicfix-ai-frontend-five.vercel.app,http://localhost:5173,http://localhost:3000`
   * `IMAGE_STORAGE_PROVIDER`: `cloudinary`
   * `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET`: Create these in your Cloudinary account; never commit them.
   * `CLOUDINARY_FOLDER`: Optional; defaults to `civicfix`.
   * `MAX_IMAGE_SIZE_MB`: `5`
7. **Storage**: Local development uses `backend/uploads/`. Render uploads require Cloudinary credentials; the API returns a clear error if persistent storage is not configured. Previously uploaded files on an ephemeral Render filesystem cannot be recovered after they have been deleted.

#### Frontend Deployment (e.g. Vercel / Netlify)
1. **Repository**: Link your CivicFix AI GitHub repository.
2. **Root Directory**: `frontend`
3. **Framework Preset**: `Vite`
4. **Build Command**: `npm run build`
5. **Output Directory**: `dist`
6. **Environment Variables**:
   * `VITE_API_URL`: `https://civicfix-ai-k1t7.onrender.com/api`

### 4. Database Migrations & Initialization
```bash
# Apply migrations to fresh database:
cd backend
alembic upgrade head
```

---

## 🔑 Pre-Seeded Test Accounts

| Role | Email | Password | Access Details |
|---|---|---|---|
| **Citizen** | `citizen@civicfix.gov` | `Citizen123!` | Reports problems, tracks tickets, views complaint statistics |
| **Staff (Roads)** | `staff.roads@civicfix.gov` | `Staff123!` | Manages road work orders, updates status, uploads repair photos |
| **Staff (Waste)** | `staff.swm@civicfix.gov` | `Staff123!` | Manages solid waste and garbage cleanup work orders |
| **Administrator** | `admin@civicfix.gov` | `Admin123!` | City analytics, priority weights, staff management, CSV export |

*(On the Login screen, click any of the 3 quick-demo buttons to instantly autofill test credentials!)*

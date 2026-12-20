# ✦ InterviewFlow

### Smart Recruitment & Interview Management Platform

**Hire Smarter. Manage Better. Connect Faster.**

A centralized recruitment platform designed to simplify job postings, candidate applications, interview coordination, evaluations, and hiring decisions.

🌐 **[LIVE DEMO – Explore InterviewFlow](https://interviewflow-flask-qp71q9s2v-hemanth11.vercel.app/)**

💻 **[GitHub – View Developer Profile](https://github.com/Heus143)**

---

## 📌 About the Project

**InterviewFlow** is a Python Flask-based recruitment and interview management platform that connects recruiters and candidates through a structured hiring workflow.

Unlike traditional job portals that primarily focus on job discovery and applications, InterviewFlow focuses on managing the recruitment process from job publication to final selection.

The platform provides dedicated dashboards for recruiters and candidates, bringing job postings, applications, interview rounds, evaluations, notifications, and job offers into one centralized system.

## ✨ Key Features

### 👨‍💼 Recruiter Panel

| Feature | Description |
|---|---|
| 📊 Dashboard | Manage recruitment activities |
| 📝 Job Publishing | Create, edit, and manage job opportunities |
| ⚙️ Interview Configuration | Configure up to 10 interview rounds per job |
| 👥 Application Management | Review and manage candidate applications |
| 📄 Resume Review | Access candidate PDF resumes |
| 🎯 Candidate Screening | Shortlist or reject applicants |
| 📅 Interview Scheduling | Schedule, reschedule, cancel, and complete interviews |
| ⭐ Candidate Evaluation | Record interview ratings and feedback |
| 🏆 Final Selection | Manage final hiring decisions |
| 📩 Job Offers | Generate offers and manage offer letters |
| 🔔 Notifications | Track recruitment updates |

### 👩‍💻 Candidate Panel

| Feature | Description |
|---|---|
| 🏠 Dashboard | View application and interview information |
| 🔎 Job Discovery | Browse available job opportunities |
| 📋 Job Details | Explore job descriptions and requirements |
| 📤 Job Applications | Apply with PDF resumes |
| 📈 Application Tracking | Monitor application progress |
| 🗓️ Interview Schedule | View interview dates and meeting details |
| 💬 Feedback | Access interview evaluation updates |
| 📩 Job Offers | Review and respond to offers |
| 👤 Profile Management | Manage candidate information |
| 🔔 Notifications | Receive recruitment updates |

### 🔐 Authentication & Security

- Secure user registration and login.
- Role-based access for recruiters and candidates.
- Password hashing.
- Forgot password and password reset workflows.
- Time-limited password reset tokens.
- Protected application routes.
- PDF file upload validation.

### 🎯 Interview Management

- Configure up to 10 interview rounds per job.
- Add custom round names and descriptions.
- Schedule candidate interviews.
- Provide online meeting links.
- Manage interview statuses.
- Record feedback, ratings, and decisions.
- Maintain interview history.

---

## 🧭 Recruitment Workflow

| Stage | Activity | User |
|---|---|---|
| 01 | Publish a job opportunity | Recruiter |
| 02 | Configure interview rounds | Recruiter |
| 03 | Browse available jobs | Candidate |
| 04 | Submit a job application | Candidate |
| 05 | Review and shortlist applications | Recruiter |
| 06 | Schedule interviews | Recruiter |
| 07 | Attend interview rounds | Candidate |
| 08 | Submit interview feedback | Recruiter |
| 09 | Make final hiring decision | Recruiter |
| 10 | Generate and respond to job offer | Both |

---

## ⚖️ InterviewFlow vs Naukri vs LinkedIn Jobs

These platforms serve related but different purposes.

| Comparison | InterviewFlow | Naukri | LinkedIn Jobs |
|---|---|---|---|
| Primary Focus | Recruitment workflow management | Job discovery and recruitment marketplace | Professional networking and job discovery |
| Job Posting | Yes | Yes | Yes |
| Candidate Applications | Yes | Yes | Yes |
| Recruiter Dashboard | Yes | Yes | Yes |
| Custom Interview Rounds | Up to 10 per job | Depends on hiring tools | Depends on hiring tools |
| Interview Scheduling | Built-in workflow | Depends on tools and integrations | Depends on tools and integrations |
| Interview Feedback | Application-linked | Depends on employer tools | Depends on employer tools |
| Job Offer Management | Application-linked | Depends on employer workflow | Depends on employer workflow |
| Candidate Dashboard | Yes | Yes | Yes |

### 💡 What Makes InterviewFlow Different?

**1. Structured Interview Management**

Recruiters can configure job-specific interview rounds instead of managing only job postings and applications.

**2. Connected Recruitment Workflow**

Applications, interviews, feedback, final selection, and job offers are connected within one application.

**3. Dedicated User Experiences**

Recruiters and candidates have separate dashboards with role-specific functionalities.

**4. Application-Level Tracking**

Interview details, evaluations, and offers are associated with candidate applications.

**5. End-to-End Recruitment Focus**

The project demonstrates a structured hiring workflow, from publishing a job to managing the final offer.

*Positioning: Naukri and LinkedIn Jobs are established job discovery and recruitment platforms. InterviewFlow is a focused recruitment workflow management application, not a replacement for their broader job marketplace and professional networking ecosystems.*

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML5, CSS3, JavaScript |
| Templating | Jinja2 |
| ORM | Flask-SQLAlchemy, SQLAlchemy |
| Authentication | Flask-Login |
| Email | Flask-Mail |
| Local Database | SQLite |
| Production Database | Neon PostgreSQL |
| Security | Werkzeug |
| Version Control | Git, GitHub |
| Deployment | Vercel |

---

## 🏛️ Application Architecture

| Layer | Responsibility |
|---|---|
| Presentation Layer | HTML, CSS, JavaScript, Jinja2 |
| Application Layer | Flask routes and business logic |
| Authentication Module | Registration, login, sessions, password reset |
| Recruiter Module | Job postings, screening, interviews, offers |
| Candidate Module | Applications, resumes, interviews, profiles |
| Notification Module | User notifications and read status |
| Data Layer | Flask-SQLAlchemy and SQLAlchemy |
| Database Layer | SQLite and Neon PostgreSQL |

**Application Flow:** User → Frontend → Flask Backend → SQLAlchemy ORM → Database

---

## 🗄️ Database Design

InterviewFlow uses nine relational database tables.

| Database Table | Responsibility |
|---|---|
| `users` | Recruiter and candidate accounts |
| `password_reset_tokens` | Password reset records |
| `jobs` | Job postings |
| `job_interview_rounds` | Configured interview rounds |
| `applications` | Candidate applications |
| `interviews` | Interview schedules and statuses |
| `feedback` | Interview evaluation records |
| `job_offers` | Candidate job offers |
| `notifications` | User notifications |

### Database Relationships

- One recruiter → Multiple jobs.
- One candidate → Multiple applications.
- One job → Multiple applications.
- One application → Multiple interviews.
- One interview → Associated feedback.
- One application → One job offer.
- One user → Multiple notifications.

---

## 📂 Project Structure

| File / Directory | Description |
|---|---|
| `app.py` | Flask application initialization |
| `config.py` | Application and database configuration |
| `models.py` | Database models and relationships |
| `routes/auth.py` | Authentication and password reset |
| `routes/recruiter.py` | Recruiter operations |
| `routes/candidate.py` | Candidate operations |
| `routes/notifications.py` | Notification management |
| `templates/` | Jinja2 HTML templates |
| `static/css/` | Stylesheets |
| `static/js/` | JavaScript files |
| `static/uploads/` | Local uploaded files |
| `requirements.txt` | Python dependencies |
| `vercel.json` | Deployment configuration |
| `init_neon_db.py` | Neon database initialization |
| `migrate_local_to_neon.py` | SQLite-to-Neon data migration |

---

## ⚙️ Installation & Setup

### Prerequisites

- Python 3.x
- pip
- Git
- Visual Studio Code

### 01. Clone Repository

    git clone YOUR_GITHUB_REPOSITORY_URL
    cd InterviewFlow

### 02. Create Virtual Environment

    python -m venv venv

### 03. Activate Environment

Windows:

    venv\Scripts\activate

### 04. Install Dependencies

    pip install -r requirements.txt

### 05. Configure Environment Variables

Create a `.env` file in the project root.

    SECRET_KEY=your_secret_key
    DATABASE_URL=
    MAIL_SERVER=smtp.gmail.com
    MAIL_PORT=587
    MAIL_USERNAME=your_email
    MAIL_PASSWORD=your_email_app_password

For local development, the configured SQLite database is used when `DATABASE_URL` is not set.

For production, configure the Neon PostgreSQL connection string through Vercel environment variables.

**Security:** Never commit `.env` files, database credentials, email passwords, or secret keys to GitHub.

### 06. Initialize Database

For local development, run:

    python app.py

For Neon PostgreSQL schema initialization:

    python init_neon_db.py

### 07. Run Application

    python app.py

Open the application:

**http://127.0.0.1:5000**

---

## ☁️ Deployment

InterviewFlow uses Vercel for application deployment and Neon PostgreSQL for production database management.

| Component | Platform |
|---|---|
| Application Hosting | Vercel |
| Production Database | Neon PostgreSQL |
| Local Development Database | SQLite |
| Source Code Management | GitHub |

### Deployment Steps

1. Push application source code to GitHub.
2. Import the repository into Vercel.
3. Configure production environment variables.
4. Add the Neon PostgreSQL connection string.
5. Configure application secrets and email settings.
6. Deploy the application.
7. Verify application routes and database connectivity.

**Production Consideration:** Vercel's `/tmp` storage is temporary. Resume and offer-letter uploads require persistent external file storage for reliable production use.

---

## 🔮 Future Enhancements

| Enhancement | Planned Capability |
|---|---|
| 🤖 AI Resume Screening | Automated resume analysis |
| 🎯 Candidate Matching | Match candidates against job requirements |
| 🧠 AI Interview Assistance | Generate job-specific interview questions |
| 📊 Analytics Dashboard | Recruitment and hiring insights |
| 📧 Automated Communication | Email and WhatsApp notifications |
| ☁️ Cloud File Storage | Persistent resume and offer-letter storage |
| 📅 Calendar Integration | Improved interview scheduling |

---

## 👨‍💻 Developer

**Hemanth Kumar Divvela**

B.Tech – Information Technology

**Areas of Interest:** Python Development · Full Stack Development · AI-powered Applications

**GitHub:** [github.com/Heus143](https://github.com/Heus143)

**Live Project:** [InterviewFlow – Open Application](https://interviewflow-flask-qp71q9s2v-hemanth11.vercel.app/)

---

## 📄 License

Developed for educational, learning, and portfolio purposes.

---

**INTERVIEWFLOW**

*Hire Smarter. Manage Better. Connect Faster.*

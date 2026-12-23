
<div align="center">

# 🎬 PromoGen AI

### AI-Powered Microdrama Promo Discovery & Ranking System

*Discover compelling stories. Identify powerful hooks. Create better promotional content.*

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Launch%20Application-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://promogen-ai-aqz86ns7tg2sgtsn2z2fcb.streamlit.app/)
[![GitHub](https://img.shields.io/badge/GitHub-Source%20Code-181717?style=for-the-badge&logo=github)](https://github.com/Uday-Kumar193/PromoGen-AI)

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Gemini](https://img.shields.io/badge/Google%20Gemini-4285F4?style=flat-square&logo=google&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![Status](https://img.shields.io/badge/Status-Working%20Prototype-success?style=flat-square)

</div>

---

## 📖 Project Overview

**PromoGen AI** is an AI-assisted promotional content discovery system designed to help content creators, marketing teams, and entertainment professionals identify promising promotional segments from microdrama screenplays.

Instead of manually reviewing multiple episodes to identify engaging moments, PromoGen AI provides a structured interface for exploring AI-evaluated promotional candidates based on storytelling elements such as emotional appeal, audience engagement, hooks, and cliffhangers.

The application transforms previously generated screenplay analysis and evaluation results into an interactive, accessible decision-support dashboard.

---

## 🎯 Problem Statement

Microdramas rely heavily on short, engaging promotional content to attract viewers. However, identifying the most compelling moments across multiple episodes can be time-consuming and subjective.

Traditional manual selection presents several challenges:

- Reviewing lengthy screenplays across multiple episodes.
- Identifying strong opening hooks and cliffhangers.
- Maintaining consistency in promotional content evaluation.
- Comparing multiple promotional candidates efficiently.
- Understanding why a particular scene may perform well.

PromoGen AI addresses these challenges through structured AI-assisted evaluation and an interactive ranking interface.

---

## ✨ Key Features

| Feature | Description |
| :--- | :--- |
| 📚 Episode Explorer | Browse previously processed screenplay episodes. |
| 🏆 Promo Ranking | Explore ranked promotional candidates. |
| 🧠 AI Evaluation | Review evaluation results generated using Google Gemini. |
| 🪝 Hook Analysis | Examine attention-grabbing storytelling elements. |
| 🎭 Cliffhanger Analysis | Identify suspenseful moments that encourage continued viewing. |
| 📊 Candidate Insights | Understand the strengths and weaknesses of promotional segments. |
| 📥 Data Export | Download ranking results in CSV and analysis data in JSON. |
| 🖥️ Interactive Dashboard | Access results through a user-friendly Streamlit interface. |

---

## 🚀 Live Application

Explore the deployed prototype without installing anything locally.

**[Launch PromoGen AI →](https://promogen-ai-aqz86ns7tg2sgtsn2z2fcb.streamlit.app/)**

**[Explore GitHub Repository →](https://github.com/Uday-Kumar193/PromoGen-AI)**

> The hosted application may take a few moments to start if the Streamlit server is inactive.

---

## ⚙️ System Architecture

The project follows a structured workflow that separates screenplay processing, AI evaluation, ranking, and result visualization.

```mermaid
flowchart TD
    A[Microdrama Screenplays] --> B[Episode Processing]
    B --> C[Promotional Candidate Identification]
    C --> D[Google Gemini Evaluation]
    D --> E[Evaluation and Ranking Results]
    E --> F[JSON and CSV Storage]
    F --> G[Streamlit Dashboard]
    G --> H[Episode Exploration]
    G --> I[Promo Ranking and Analysis]
    G --> J[Downloadable Reports]
```

> Screenplay processing and Gemini evaluation are upstream, offline stages. The current deployed application consumes their previously generated results rather than executing these stages in real time.

---

## 🔍 How It Works

### 01 — Screenplay Data Preparation

Processed screenplay episodes are organized into structured JSON data for convenient exploration.

### 02 — Promotional Candidate Identification

Potential promotional segments are identified based on their storytelling characteristics and ability to attract audience attention.

### 03 — AI-Assisted Evaluation

Google Gemini-generated evaluation results provide structured insights into promotional candidates, including their hooks, cliffhangers, strengths, and weaknesses.

### 04 — Ranking and Comparison

Previously generated ranking results allow users to compare promotional candidates and identify promising segments.

### 05 — Interactive Visualization

The Streamlit dashboard presents episode information, promotional recommendations, evaluation results, and downloadable data.

---

## 🛠️ Technology Stack

| Technology | Purpose |
| :--- | :--- |
| Python | Application development and data processing |
| Streamlit | Interactive web application |
| Google Gemini API | Upstream AI-assisted content evaluation |
| Pandas | Data manipulation and ranking visualization |
| JSON | Structured screenplay and evaluation data |
| CSV | Ranking storage and downloadable results |
| GitHub | Source code management |
| Streamlit Community Cloud | Application deployment |

---

## 📂 Project Structure

```text
PromoGen_AI/
│
├── app.py
│   └── Main Streamlit application
│
├── requirements.txt
│   └── Project dependencies
│
├── .env.example
│   └── Environment configuration template
│
├── README.md
│   └── Project documentation
│
└── data/
    ├── all_episodes.json
    ├── promogen_corrected_gemini_results.json
    └── promogen_corrected_final_ranking.csv
```

---

## 💻 Local Installation

### Prerequisites

- Python
- Git
- VS Code or another Python development environment

### Step 1 — Clone the Repository

```bash
git clone https://github.com/Uday-Kumar193/PromoGen-AI.git
cd PromoGen-AI
```

Alternatively, download the repository as a ZIP file and extract it.

### Step 2 — Create a Virtual Environment

**Windows**

```bash
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Launch the Application

```bash
streamlit run app.py
```

### Step 5 — Open in Browser

Navigate to:

```text
http://localhost:8501
```

Use the URL displayed in your terminal if a different port is assigned.

---

## 📊 Promotional Evaluation Insights

The application helps users examine the following storytelling characteristics:

| Evaluation Aspect | Significance |
| :--- | :--- |
| Opening Hook | Ability to capture immediate attention |
| Emotional Appeal | Potential to create an emotional connection |
| Narrative Tension | Ability to maintain audience interest |
| Cliffhanger | Potential to encourage continued viewing |
| Strengths | Effective elements of the promotional candidate |
| Weaknesses | Areas that may reduce promotional effectiveness |

AI-generated evaluations are intended to support creative decision-making rather than replace human editorial judgment.

---

## 🌐 Potential Use Cases

- **OTT Platforms:** Discover promising promotional segments from episodic content.
- **Content Creators:** Identify engaging moments for short-form promotions.
- **Marketing Teams:** Compare promotional candidates before campaign planning.
- **Production Studios:** Support screenplay-based promotional decisions.
- **Creative Editors:** Explore storytelling insights before selecting scenes for editing.

---

## 📌 Current Prototype Scope

### Implemented

- [x] Processed screenplay exploration
- [x] Promotional candidate visualization
- [x] AI-generated evaluation review
- [x] Promotional ranking display
- [x] Strength and weakness analysis
- [x] CSV and JSON export
- [x] Cloud deployment

### Future Development

- [ ] Direct screenplay upload
- [ ] Automated screenplay parsing
- [ ] Real-time Gemini API integration
- [ ] Dynamic promotional candidate generation
- [ ] Customizable evaluation criteria
- [ ] Video-based scene extraction
- [ ] Automated promotional video generation
- [ ] Audience engagement prediction

The current version is a functional proof of concept focused on exploring and analyzing precomputed promotional recommendations.

It does not currently generate new promotional analyses from uploaded screenplays or automatically edit video clips.

---

## 🔐 Security & Responsible AI

- API credentials should be managed using environment variables.
- Sensitive API keys should never be committed to GitHub.
- Screenplay content should be processed only with appropriate authorization.
- AI-generated recommendations should be reviewed by human editors.
- Evaluation scores represent AI-assisted assessments, not guaranteed audience engagement or commercial performance.

---

## 🎓 Developer

**Uday Kumar**

- **Institute:** National Institute of Technology Calicut
- **Department:** Electronics and Communication Engineering
- **Roll Number:** B230594EC
- **GitHub:** [Uday-Kumar193](https://github.com/Uday-Kumar193)

---

<div align="center">

### 🎬 From Screenplays to Smarter Promotions

**Artificial Intelligence × Storytelling × Content Discovery**

If you find this project interesting, consider giving the repository a ⭐.

[![Launch Application](https://img.shields.io/badge/Explore-PromoGen%20AI-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://promogen-ai-aqz86ns7tg2sgtsn2z2fcb.streamlit.app/)

**Developed by Uday Kumar | NIT Calicut**

</div>

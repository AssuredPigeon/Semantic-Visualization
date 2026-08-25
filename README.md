# 🔬 Semantic Visualization

**Interactive research platform for visualizing and analyzing GSGP (Geometric Semantic Genetic Programming) training evolution**

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=for-the-badge&logo=flask&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-Interactive-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)
![License](https://img.shields.io/badge/License-GPL_v3-blue?style=for-the-badge)

---

## 📌 Overview

Semantic Visualization is a research tool developed at **UABC / TecNM Tijuana** to explore how genetic programming populations evolve in semantic space across generations. Upload a CSV with training data and instantly see 2D/3D projections, convergence analysis, and AI-powered interpretation.

---

## ✨ Features

### 📈 Visualization Engine
- **2D & 3D scatter plots** with Plotly — generation-by-generation animation with Play/Pause controls.
- **3D Generation View** — converts 2D data into 3D using generation number as the Z axis.
- **Real-time 3D rotation** with smooth camera animation.
- **Focus Mode** — full-screen immersive view with a compact floating toolbar.
- **8 color palettes** (Viridis, Plasma, Inferno, Magma, Cividis, Blue-Red, Purple-Pink, Spectrum).

### 📉 Dimensionality Reduction
- **4 methods** with interactive switching: PCA, t-SNE, Kernel PCA, UMAP.
- Automatic 2D/3D detection based on data dimensions.

### 🤖 AI Interpretation
- **Google Gemini API** integration for automatic analysis of evolutionary patterns.
- Auto-generated **PDF reports** with ReportLab — includes statistical metrics, convergence charts, and narrative analysis.
- Interpretation history with downloadable reports.

### 💾 Export & Downloads
- **Server-side animated GIF engine** (matplotlib + Pillow) — supports 2D/3D scatter, rotation, progressive evolution trace, and convergence charts.
- **PNG export** for all charts via Plotly.
- Instant downloads — all rendering happens server-side.

### 🌐 Internationalization
- **Bilingual UI** (English / Spanish) with one-click toggle.
- `data-i18n` attribute system with `localStorage` persistence.

---

## 🗂️ Project Structure

```text
Semantic-Visualization/
├── backend/
│   ├── app.py                       # Flask app & API routes
│   ├── processor.py                 # CSV data processing & generation parsing
│   ├── visualization_auto.py        # Auto 2D/3D detection
│   ├── visualization_2d.py          # 2D projection logic
│   ├── visualization_3d.py          # 3D projection logic
│   ├── dimensionality_reduction.py  # PCA, t-SNE, KPCA, UMAP
│   ├── statistics_module.py         # Statistical analysis
│   ├── interpretation.py            # AI interpretation orchestrator + PDF generation
│   ├── gemini_client.py             # Google Gemini API client
│   ├── gif_generator.py             # Server-side GIF rendering engine
│   └── requirements.txt
├── frontend/
│   └── static/
│       ├── css/
│       │   └── styles.css
│       ├── js/
│       │   ├── script.js            # Main visualization controller (~3500 lines)
│       │   └── i18n.js              # Internationalization module (EN/ES)
│       ├── templates/
│       │   ├── index.html           # Landing page
│       │   └── visualization.html   # Main visualization page
│       └── images/
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.12+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/AssuredPigeon/Semantic-Visualization.git
cd Semantic-Visualization

# Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate    # macOS/Linux

# Install dependencies
pip install -r backend/requirements.txt
```

### Configuration

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_google_gemini_api_key_here
```

> **Note:** The Gemini API key is optional. The core visualization works without it; it is only required for the AI Interpret feature.

### Run

```bash
python backend/app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

---

## 📊 Usage

1. Open the app and upload a CSV file with GSGP training data.
2. Explore the scatter plot — use **Play** to animate across generations.
3. Toggle **3D Generation View** to see evolution in 3D.
4. Enable **Evolution of Best Solution** to track the best individual's path.
5. Add the **Convergence** chart to see fitness over time.
6. Click **AI Interpret** to generate a Gemini-powered analysis report (PDF).
7. Download **GIF** or **PNG** exports of any chart.
8. Switch languages with the **EN/ES** toggle.

---

## 🛠️ Tech Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python, Flask |
| **AI** | Google Gemini API |
| **Visualization** | Plotly.js, matplotlib |
| **Dimensionality Reduction** | scikit-learn (PCA, t-SNE, KPCA), umap-learn |
| **PDF Generation** | ReportLab |
| **GIF Engine** | matplotlib + Pillow |
| **Frontend** | Vanilla JS, Tailwind CSS, KaTeX |
| **i18n** | Custom data-attribute system |

---

## 👥 Authors

- **Daniel Tornero Solano**
- **Ainy Contreras Mendoza**
- **Diana Sarai Hernández Fierro**
- **José Manuel Muñoz Contreras**
- **Leonardo Trujillo**

---

## 📝 License

This project is licensed under the **GNU General Public License v3.0** — see the source file headers for details.

---

## 🏆 Presentations

- 📄 **Academic Week — Instituto Tecnológico de Tijuana** | Nov 2025 — Poster: *"Semantic Visualization"*
- 🎓 **Postgraduate Seminar in Engineering Sciences** | TecNM Tijuana | Mar 2026 — Talk: *"Semantic Space Visualization in Augmented Reality"*

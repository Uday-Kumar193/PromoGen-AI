# PromoGen AI

AI-powered Microdrama Promo Discovery System.

## Features

- Explore processed screenplay episodes.
- View recommended promotional clips.
- Inspect hook, cliffhanger, strengths and weaknesses.
- Review Gemini evaluation scores.
- Export ranking CSV and analysis JSON.

## Project Structure

```text
PromoGen_AI/
├── app.py
├── requirements.txt
├── .env.example
├── README.md
└── data/
    ├── all_episodes.json
    ├── promogen_corrected_gemini_results.json
    └── promogen_corrected_final_ranking.csv
```

## Run in VS Code

1. Extract the ZIP file.
2. Open the PromoGen_AI folder in VS Code.
3. Open a terminal in the project folder.
4. Create a virtual environment:

   Windows:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Start Streamlit:

   ```bash
   streamlit run app.py
   ```

7. Open the local URL displayed in the terminal.

## Current Prototype Scope

This version displays and explores the previously generated
promo recommendations. It does not yet run screenplay parsing
or new Gemini analyses from uploaded files.

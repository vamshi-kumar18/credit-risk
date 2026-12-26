# Credit risk simulator

Move the threshold to see how many defaults a review team could identify across 300 synthetic loan applications.

![Interactive dashboard](preview.png)

## What the results show

At a 0.50 cutoff, 116 cases were flagged, including 20 of 37 defaults. Logistic regression achieved 0.649 test ROC AUC. Scores are uncalibrated. This educational demo must never be used for lending decisions.

## Publish on GitHub Pages

Upload the contents of this folder to a dedicated repository. Keep docs/index.html directly under docs. Under Settings → Pages choose Deploy from a branch, main and /docs, then save. Use the URL GitHub provides after deployment.

Preview the site with `python3 -m http.server 8080 --directory docs` and open http://localhost:8080/. The site uses fixed synthetic results. Retraining the Python model does not change the public sample.

## Run locally

Start in the repository root. Use Python 3.11. On Windows use py -3.11 and activate with .venv\Scripts\Activate.ps1 in PowerShell.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.train --n-trials 10
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/. Training generates the sample and model locally. Restart the API after retraining. Use POST /predict for scoring and /docs for the API schema. SQL scripts are optional and require a private PostgreSQL database.

## Verify and explore

Run `python -m pytest -q` from the repository root. See [technical notes](REFERENCE.md) for the data and approach.

- **docs/** contains the published site. Keep private data, credentials and model files out of this directory.
- **src/** contains the analysis and data preparation code.
- **tests/** contains automated checks.
- **api/** contains the dashboard source.

Review data and third-party licensing before redistribution. Only publish material you are authorized to share.

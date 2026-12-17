# Care for All — EpionZooCare (CFA-R1)

Standalone research prototype for PetFinder.my AI Fur Good. No real animals, shelter verification, payment processing, medical diagnosis, proprietary EpionZooCare source, or live site scraping. Browser records are in-memory only. Choose a fictional campaign, generate a care report, simulate $5 checkout with $2 support allocation, and inspect the resulting ledger.

## Run
Open docs/index.html (or demo/index.html in the local archive) directly. No backend/API/account required. Static hosting for the demonstration only.

## Reproduce
Run CareForAll_Kaggle.ipynb end to end with CPU, or install Python packages in requirements.txt and run:
```sh
python train.py --out demo
node tests/test_core.js
python tests/parity.py
```
If published under docs/, use a local copy of docs as demo for tests. For authorized historical data: python train.py --csv /path/to/train.csv --out demo. Do not redistribute raw competition data. Evaluate fresh results and update the public demo and writeup together. Synthetic model statistics are not evidence of real-world performance. Version e6be69bd72f9eccb is the R1 synthetic model.

The model provides optional listing-duration ordering only; a user chooses the case. It does not assess medical urgency. This static demo is not production payment security; production requires server authorization, verification, payment reconciliation, fraud/bot controls and compliance review.

## Licensing
The repository owner must apply the applicable approved software and documentation licenses after confirming rights and competition terms. This template does not itself grant a license. 

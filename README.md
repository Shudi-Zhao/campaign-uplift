# Campaign Uplift

Most marketing models predict who will buy. Some of those people would have bought anyway. This project asks a different question: whose behavior does an email change, which email should they get, and is targeting worth it at all?

**Status:** phase 3 of 6. Seven targeting policies were compared on the development customers. The final test on held-back customers has not been run.

**So far, on development customers only:** the uplift models did not beat sending everyone the men's email. The men's email worked for every group of customers, so there was little to gain from choosing between emails.

![Extra visits from each email by what customers bought before](docs/results/phase3-who-responds.png)

## Run it

Needs macOS or Linux with Python 3.13. Raw data goes to `UPLIFT_LOCAL_DIR`, outside this repo.

```
make setup    # environment
make data     # download both files and check them
make phase1   # data checks, average effects, split
make phase2   # test the measuring tools on data with known answers
make phase3   # compare targeting methods, development customers only (about 90 seconds)
make charts
make test
```

Results: [phase 1](docs/results/phase1.md), [phase 2](docs/results/phase2.md), [phase 3](docs/results/phase3.md). Plan for the final test: [docs/analysis-plan.md](docs/analysis-plan.md). Reasoning: [docs/explain.md](docs/explain.md).

## Data

Neither file is stored here. `make data` fetches them from the source.

- **Hillstrom email test**, by Kevin Hillstrom, [MineThatData](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html). 64,000 past customers of one retailer, 2008. It tests emails, not discounts.
- **Criteo uplift v2.1**, from [Criteo](https://huggingface.co/datasets/criteo/criteo-uplift), described in Diemert and others, 2018. License CC BY-NC-SA 4.0, non-commercial use. Criteo changed the sampling, so the file cannot show how well the ads really worked. It is used here only to compare methods.

# Return30 · Early Readmission Patterns in Diabetes Care

Return30 explores how prior inpatient stays relate to readmission in under 30 days. It uses a fixed public sample from [UCI](https://doi.org/10.24432/C5230J). See [SOURCE.md](SOURCE.md) for the sample design, attribution and CC BY 4.0 licence. This classroom study cannot guide patient care.

![Return30 dashboard comparing early readmission by prior hospital stays](Return30.png)

## Run the study in Google Colab

[Open the notebook in Colab](https://colab.research.google.com/github/Rahulai24/Return30/blob/main/Return30.ipynb) with an account that has access to this repository. Alternatively, download [Return30.ipynb](Return30.ipynb) and open it using **File → Upload notebook** in [Google Colab](https://colab.research.google.com/). Choose **Runtime → Run all** on a CPU runtime. The notebook includes the same 5,000 sample visits as the website, so you can run it without cloning this repository or starting a server.

Change the length of stay to **1–3 days** and rerun that cell. Then change the decision threshold from **0.35** to **0.15**. Check both the number of early returns detected and the number of false alarms.

## Run the local website on macOS

Install Python 3.11–3.13. Download and extract the project, then open Terminal in the folder that contains `run.py`. The first run needs an internet connection to install the Python libraries.

```sh
bash START.command
```

1. Keep Terminal open. The browser opens [Return30](http://127.0.0.1:5050/). If it is already open, just use that tab.
2. Click **Run study** once. Wait for **Done**. It recomputes the results from the CSV. No sign-in, file upload or API key is needed.
3. Use the blue button at the bottom right or the right arrow key to move forward. The left arrow goes back. **Presenter notes** shows a short explanation for the current screen. Hide it before sharing your screen.
4. To stop the live app, switch to its Terminal window and press **Control+C**.

For a rehearsal or a backup, open **Practice.html** directly in a browser. It works with no server, internet or installation. It shows the saved results and responds to the same controls. The **Saved results** label replaces **Run study** because this version does not recompute the models.

## Four screens in three minutes

| Click | What to explain |
| --- | --- |
| **Return rates** | One row represents one hospital stay. Of 5,000 visits, 539 led to a return in under 30 days. Compare 7.89% with no prior stays and 27.07% with at least three. Choose **1–3 days** and point to 42 out of 144, then restore **All stays**. |
| **Association rules** | Both methods found seven rules. Rule 1 matches three or more prior stays with no recorded change to diabetes medication. The rate was 28.33% versus 10.78% overall. This association cannot show a medication effect. |
| **Visit groups** | K-means grouped visits by five measurements before seeing readmission outcomes. Group 5 had the highest return rate, 88 out of 321 or 27.4%. |
| **Decision tree** | At **0.35** the model caught 10 of 125 returns and raised 26 false alarms. At **0.15** it caught 47 and raised 213 false alarms. A lower cutoff flags more visits. |

Finish with **Start again**. Open **Study details** and choose **Download results as JSON** if asked to show the evidence.

## If the page does not open

If you need to restart the app, run `bash START.command` in the project folder. If port 5050 is already in use by Return30, open the link above. If another app owns it, run `bash START.command --port 5051`. On a new machine, unzip the whole folder and install Python 3.12. The first launch needs internet to install the packages from requirements.txt. On Windows with Python 3.12, use START-Windows.bat. The project was tested on macOS.

## Code map

| File | Purpose |
| --- | --- |
| sample_uci.py | Selects 5,000 visits from the original archive by a reproducible hash and replaces identifiers. |
| pipeline.py | Cleans the extract, groups visits with SQLite, standardises five clustering inputs and splits the prediction data by patient. |
| mining.py | Implements Apriori and FP-Growth independently. The counts for every frequent itemset must agree. |
| run.py | Hosts the app on the Mac. GET /api/aat reads the latest results. POST /api/aat/run recomputes them. |
| main.jsx and style.css | Display the four React screens and their presentation controls. The bundled copy in Practice.html switches to live analysis when served by Flask. |
| storage | The live process creates visits.csv, return30.db and study.json. |
| results.json and Return30.png | Saved results and a screenshot of the first chart. |

From the project folder, after the first setup, run these commands to check the calculations.

```sh
.venv/bin/python run.py --check
.venv/bin/python -m unittest test_results -v
```

Only developers changing the interface need Node.js. Run `npm ci --ignore-scripts` and `npm run build`, then run `.venv/bin/python offline.py` to regenerate the bundled copy after running the analysis. For live editing, leave the Python app on port 5050 and run `npm run dev` in a separate terminal. Open the link that Vite prints.

The two miners consider up to three items with at least 1% support, 15% confidence and 1.3 lift. The six input attributes for mining are age band, prior stays, diabetes medication use, medication change, diagnosis count and medication count. K-means uses five groups and ten initialisations. The decision tree has maximum depth five and at least 20 training visits per leaf. The patient split uses seed 42. The threshold comparison reuses one test set and cannot identify the best deployment threshold.

from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
from textwrap import shorten

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from openpyxl import load_workbook
from PIL import Image, ImageDraw, ImageFont


SOURCE = Path("/Users/macbook/Downloads/Fong_Hai_Hua_TP070408_FYP_Complete_Chapter_1-6.docx")
OUTPUT = Path("/Users/macbook/Downloads/Fong_Hai_Hua_TP070408_FYP_Complete_Chapter_1-6_Revised_Clean.docx")
GANTT_SOURCE = Path("/Users/macbook/Downloads/FloodSense_MY_FYP_Gantt_Chart.xlsx")
GANTT = Path("/Users/macbook/Downloads/FloodSense_MY_FYP_Gantt_Chart_Report.png")


PARAGRAPHS = {
    3: "I would like to express my sincere appreciation to my project supervisor, Ms. Mary Ting, for her guidance, constructive feedback and support throughout this Final Year Project. Her advice helped refine the research direction, methodology and presentation of the report.",
    4: "I also thank the project manager, Ms. Nur Amira, for the briefings, coordination and guidance that helped keep the project aligned with the academic requirements.",
    5: "I am grateful to the questionnaire respondents for contributing their time and views. Their responses informed the requirements and design priorities of the FloodSense MY browser-based flood-risk prototype.",
    6: "Finally, I thank my family and friends for their patience, encouragement and moral support throughout the project.",
    18: "FloodSense MY is a browser-based academic decision-support prototype for Klang Valley. It estimates whether hourly weather patterns resemble recorded state/day flood-event conditions and displays this result separately from official MET Malaysia and JPS monitoring information. It is not an official warning service and does not predict exact hourly onset, station occurrence, flood depth or river danger level.",
    19: "The study combined a 76-response requirements survey, time-aware machine learning and rapid prototyping. The data workflow validated 385,728 hourly weather records for four locations from 2000 to 2010, joined them with official daily labels, and produced 385,636 cleaned rows with 15 features. Only 5.84% of rows were positive, so validation F2 rather than accuracy alone guided model selection.",
    20: "Four classifiers were compared under temporal train, validation and test periods. Weighted Histogram Gradient Boosting achieved the highest validation F2 and was selected at threshold 0.496077. On the held-out test period it achieved 80.10% recall, 7.24% precision, F2 of 0.266 and ROC-AUC of 0.718, with a 47.62% false-positive rate and approximately 12.8 false positives per true positive. The false-alarm burden prevents operational warning use.",
    21: "The FastAPI prototype provides prediction, exploration, official context, optional geolocation and consent-based email delivery. Thirty-nine automated tests were previously reported as passing, while UAT remains pending. The application still loads a separate 12-feature Random Forest artifact at threshold 0.194530, so the screenshots do not demonstrate deployment of the selected HGB model. The contribution is therefore a transparent research prototype that aligns with, and may potentially support, SDG 13.",
    22: "Keywords: Flood risk, machine learning, Histogram Gradient Boosting, FastAPI, visual analytics, Malaysia",
    139: "Flooding remains one of Malaysia's most serious and disruptive natural hazards, affecting settlements, transport systems, economic activity and public safety. The Department of Irrigation and Drainage Malaysia classifies local floods broadly as monsoonal, flash or tidal. The Department of Statistics Malaysia reported RM933.4 million in flood-related losses in 2024, showing that flood management remains a current national concern (Department of Irrigation and Drainage Malaysia, n.d.; Department of Statistics Malaysia, 2025).",
    140: "Within this wider context, flash floods are particularly important in urban areas because they develop rapidly, are highly localised and may leave little time for response. The World Meteorological Organization notes that rapid rainfall-runoff changes make flash floods difficult to forecast and require finer temporal information than slower river floods. Kuala Lumpur and the Klang Valley provide a relevant study area because dense development, exposed transport networks and recurring flood disruption increase the consequences of short-notice events (World Meteorological Organization, n.d.-a; Bhuiyan et al., 2018; Wan Mohtar et al., 2020).",
    141: "This project is an academic machine-learning study of recorded flood-event risk conditions, not a replacement for official warning systems. FloodSense MY uses historical hourly weather patterns to generate a classifier score and risk band, then presents that estimate separately from official monitoring information. Its contribution to Sustainable Development Goal 13 is therefore cautious: the prototype supports climate-risk awareness and demonstrates a possible pathway for preparedness communication, but it does not establish measurable reductions in flood impacts (United Nations, n.d.-a, n.d.-b).",
    144: "Malaysia already has substantial hydrological monitoring and warning infrastructure. Public Infobanjir publishes real-time rainfall and water-level observations, while PRABN supports forecasts and warnings in river basins where operational models are available. The problem is therefore not an absence of official data; rather, existing public services are primarily designed for monitoring, threshold status and formal warning dissemination (Public Infobanjir, n.d.-a, n.d.-c, n.d.-d).",
    145: "The research gap is narrower than simply adding another flood dashboard. Urban flash floods are fast and local, whereas the available project labels record a coarser state/day event condition. Machine learning can test whether historical weather patterns provide useful sensitivity, but it cannot convert coarse labels into exact hourly or station-level truth. The project therefore investigates a transparent academic estimate while keeping official monitoring separate and examining the trade-off between detecting positive conditions and generating false alarms (Aghenda et al., 2025; Hamid et al., 2022; Santos et al., 2025).",
    146: "The final dataset contains hourly historical weather for Kajang, Klang, Kuala Lumpur and Subang Jaya joined to daily flood-event labels. After feature warm-up, 385,636 rows and 15 predictors remain. This is sufficient for time-aware model benchmarking, but the coarse labels, historical period and absence of drainage, terrain and water-level variables limit the claim to a model-based indication of recorded event conditions rather than operational flash-flood forecasting.",
    148: "The aim of this project is to develop and critically evaluate a browser-based machine-learning prototype that estimates recorded flood-event risk conditions for selected Klang Valley locations using historical weather data and presents the results with transparent supporting evidence.",
    151: "To review Malaysian flood monitoring practice, relevant environmental variables and machine-learning approaches to flood-risk estimation.",
    152: "To validate, preprocess and temporally align historical hourly weather data with official state/day flood-event labels for four Klang Valley locations.",
    153: "To compare four classification algorithms, select a model and threshold using validation F2, and evaluate the selected model once on a held-out later period.",
    154: "To design, implement and software-test a FastAPI browser prototype that separates official monitoring context from the machine-learning estimate and communicates scope, privacy and safety limitations clearly.",
    156: "The implemented scope is intentionally limited to an academic prototype for Kajang, Klang, Kuala Lumpur and Subang Jaya. It uses a 15-feature historical weather contract and a binary state/day event target. The browser system provides model-based assessment, historical exploration, separate official context, optional location support and consent-based email delivery. It is not a national forecasting platform, an official warning service or a substitute for MET Malaysia, JPS, Public Infobanjir or PRABN.",
    161: "Tangible benefit. The project demonstrates a reproducible path from source validation and temporal feature engineering to model comparison, software testing and browser-based presentation. It also documents where research evidence and deployment artifacts do not yet align.\nIntangible benefit. FloodSense MY may support learning and climate-risk awareness by presenting weather evidence, model limitations and official information in one interface. No claim is made that the prototype has improved safety, changed behaviour or reduced flood losses.",
    163: "Chapter 1 introduces the problem, aim, objectives, scope and project plan. Chapter 2 critically reviews Malaysian flood monitoring, relevant predictive research and the technical choices used in the project. Chapter 3 explains requirements gathering, data preparation, temporal evaluation and system-development methods. Chapter 4 documents the implemented architecture and interfaces. Chapter 5 presents the dataset, model, survey and software-testing results. Chapter 6 evaluates objective achievement, limitations, SDG 13 alignment and prioritised future work.",
    165: "Table 2 records the original investigation-report schedule. The complete project timeline, including data engineering, modelling, FastAPI implementation, testing, final-report work and pending pre-submission tasks, is shown in the updated Gantt chart in Appendix F.",
    174: "This chapter reviews the literature that supports FloodSense MY. It begins with floods and urban flash-flood exposure, then examines Malaysian monitoring practice, digital systems, machine learning and related studies. The final sections critically connect that evidence to the project's data constraints, model comparison, evaluation measures and implemented browser architecture.",
    197: "Digital systems improve flood management by converting observations into maps, dashboards, thresholds and warning channels. Public Infobanjir demonstrates this transition by publishing hydrological station data, while the WMO Flash Flood Guidance System helps forecasters interpret rainfall and catchment response. These operational systems combine governance, instrumentation and expert procedures that a student prototype cannot reproduce (Public Infobanjir, n.d.-c; World Meteorological Organization, n.d.-a).",
    198: "Monitoring and machine-learning estimation must nevertheless be distinguished. Official rainfall, river levels and warnings describe current authoritative conditions. A classifier trained on historical patterns generates a separate analytical estimate whose validity depends on its labels, features and evaluation period. FloodSense MY therefore displays official MET Malaysia and JPS context separately from its own model output; those live feeds are not presented as training or prediction inputs.",
    200: "Recent reviews show substantial growth in machine-learning and deep-learning flood research, especially where fine-resolution rainfall, water-level and discharge data are available (Aghenda et al., 2025; Santos et al., 2025). However, the popularity of LSTM, ANN or CNN methods does not establish their suitability for this project. Model choice must follow the structure and quality of the available tabular data, the coarseness of the target and transparent validation results.",
    201: "Mosavi et al. (2018) emphasise robustness and effectiveness in addition to accuracy. For this project, that implies comparing simpler and ensemble classifiers under a temporal split, reporting precision-recall trade-offs and resisting post-hoc selection on the held-out test period. The literature supports candidate families, but it does not justify declaring one model universally superior before local evaluation.",
    203: "Malaysian studies provide relevant but non-transferable evidence. Lim Xiao Wei et al. (2025) compared Logistic Regression, Random Forest and LSTM on Puchong data; Faruq et al. (2020) used LSTM for Klang River water-level forecasting; and Hadi et al. (2024) compared supervised models for the Dungun River. Their results show that both tabular and sequential approaches can be useful, but differences in geography, target definition, variables and time periods prevent their reported best model from determining the choice for FloodSense MY.",
    208: "The wider literature confirms that data-driven flood prediction is a credible research area, but it also highlights the gap between operational guidance systems and a small academic classifier. FloodSense MY applies established evaluation ideas to a Malaysian case while explicitly limiting its claims to the available weather features and state/day labels.",
    221: "The implemented data pipeline uses Open-Meteo archive data to provide hourly historical weather variables for four Klang Valley coordinates. ERA5-Land remains a relevant future extension because it offers long-term gridded land variables, but it was not an input to the final model (Open-Meteo, n.d.; Copernicus Climate Change Service, 2019).",
    222: "JPS daily event records provide the official target context. Public Infobanjir and related DID systems remain important for interpreting operational rainfall and water-level statuses, but live official feeds displayed by the application are not machine-learning inputs. This separation prevents official monitoring from being mistaken for model-generated evidence (Public Infobanjir, n.d.-b, n.d.-d).",
    224: "The final research contract contains 15 predictors: current precipitation and rain; 3-, 6-, 12- and 24-hour rainfall accumulations; 1-, 3- and 6-hour rainfall lags; temperature, relative humidity, pressure, cloud cover, wind speed and shallow soil moisture. These variables capture recent rainfall build-up and supporting weather context, but they do not represent drainage capacity, terrain, river level or discharge.",
    225: "The target is a binary recorded state/day flood-event condition joined to hourly weather rows. It does not identify exact hourly onset, a specific station, flood depth or danger level. The defensible interpretation is therefore whether the weather pattern resembles the recorded positive condition, not an exact chance of flooding at a particular hour.",
    229: "Four classifiers were benchmarked: balanced Logistic Regression as a transparent linear baseline, balanced Decision Tree as a simple nonlinear baseline, weighted Random Forest as a bagged ensemble, and weighted Histogram Gradient Boosting as a boosting ensemble. The choice was not made from literature preference. Each candidate and threshold was assessed on the same validation period using F2, with the later test period reserved for one final evaluation. LSTM was excluded because the coarse state/day label does not support a defensible sequence-to-onset claim (Scikit-learn developers, n.d.).",
    231: "Because only 5.84% of cleaned rows are positive, accuracy is insufficient. The evaluation therefore reports precision, recall, F1, F2, ROC-AUC and the confusion matrix. F2 is used for validation selection because it weights recall more heavily, while precision, false-positive rate and false positives per true positive expose the resulting alert burden. A date-based train-validation-test split prevents nearby hourly observations from leaking randomly across subsets.",
    233: "The implemented browser stack uses FastAPI for request handling and application logic; Jinja2, HTML, CSS and JavaScript for presentation; Plotly and Leaflet for charts and maps; pandas and scikit-learn for data and modelling; CSV/JSON artifacts for research outputs; and SQLite for optional subscription records. Open-Meteo supplies weather scoring data, while MET Malaysia and JPS data obtained through data.gov.my provide separate official context.",
    235: "Implemented system modules",
    236: "The implementation separates presentation, application logic, model artifacts and storage, official live context, weather scoring, and optional delivery. This modular description reflects the actual repository and clarifies which sources contribute to model scoring and which are displayed only as authoritative context.",
    241: "The literature establishes flood risk as a continuing Malaysian concern and confirms the relevance of rainfall, water level and recent accumulation. It also shows that official monitoring already exists and that operational systems depend on data and governance beyond the scope of an FYP. The research gap is therefore not a lack of dashboards, but the need to examine whether a transparent historical-pattern classifier can add academic decision-support value without being confused with official warning.",
    242: "This review supports the project's comparison of four tabular classifiers, time-aware evaluation and browser delivery. It does not support claims of exact flash-flood onset or universal model superiority. Those claims remain limited by the state/day target, four-location coverage, historical period and absence of key hydrological and geographic variables.",
    248: "This chapter explains the completed research and development process. It covers the hybrid methodology, questionnaire-based requirements gathering, data validation and temporal alignment, feature engineering, model comparison, held-out evaluation, and the FastAPI system-development approach. The method therefore connects the analytical workflow with the user-facing prototype while keeping their evidence types distinct.",
    251: "A hybrid methodology was adopted. CRISP-DM structured problem understanding, data understanding, preparation, modelling, evaluation and deployment-oriented review, while rapid prototyping supported iterative interface development. This combination was suitable because changes to the target, features or evaluation could be traced into the browser design rather than treated as separate work (IBM, n.d.).",
    252: "Rapid prototyping was used for the dashboard because risk wording, official-source separation, location fallback and privacy controls required iterative review. The approach did not replace formal evaluation: model validity was assessed through temporal validation and testing, while implementation behaviour was assessed through automated and manual software tests.",
    254: "The hybrid approach was selected because a software-only method would not explain source validation, class imbalance, temporal leakage, model selection or held-out evaluation. Conversely, a data-mining-only method would not cover request validation, presentation, location handling, official-feed context, consent or delivery logic. CRISP-DM therefore provided the analytical core, and rapid prototyping provided the implementation and communication cycle.",
    259: "The project was primarily dataset-based, with a questionnaire used only for requirements gathering. The survey did not train the model or validate predictive performance. It gathered views on flood awareness, current information practices, perceived dashboard usefulness, expected features and trust in AI-based estimates.",
    261: "Google Forms was used to organise the information sheet, consent gate and structured items. Multiple-choice, checkbox, five-point scale and open-ended questions supported descriptive summaries and requirement-oriented interpretation. The instrument was a convenience survey rather than a representative national sample.",
    281: "Eligible respondents were members of the public aged 18 years or older. The online convenience sample produced 76 responses retained for analysis. Appendix G contains 77 numbered demographic rows, but no raw export, timestamp or inclusion flag was supplied to identify the additional record. The report therefore retains n = 76 for the existing analysis and records reconciliation as required before submission rather than guessing which row to remove.",
    283: "The form began with an information sheet and consent section. Respondents confirmed voluntary participation, academic use of responses, confidentiality and adult status before continuing. These controls supported informed consent, although the project does not claim a comprehensive human-subject audit beyond the supplied ethics materials.",
    285: "The questionnaire contained eight sections: information and consent; respondent background; flood awareness and experience; current monitoring and information sources; need for a flood-risk system; feature expectations; trust and acceptance of AI-based estimation; and additional feedback. The sections were mapped to interface and communication requirements rather than model training.",
    286: "Table 11 summarises the survey design, analytical purpose and evidence limitations.",
    289: "The survey analysis used the retained set of 76 valid responses. Frequencies and percentages describe categorical items; means and standard deviations summarise selected five-point items; and Chapter 5 adds Wilson 95% intervals for selected proportions and approximate confidence intervals for Likert means. These statistics quantify uncertainty within the sample but do not make the convenience sample representative of Malaysia.",
    291: "The demographic profile was concentrated in Kuala Lumpur and Selangor and was not balanced across age and gender groups; 77.6% of the analysed respondents were female, and the sample did not cover the youngest or oldest adult bands evenly. The results are therefore useful for eliciting requirements from this group, but they should not be generalised to the Malaysian public. The unresolved 76-versus-77 appendix discrepancy further requires reconciliation before final submission.",
    308: "Respondents reported high awareness of flood issues (mean 4.58, SD 0.57) and high perceived seriousness (mean 4.42, SD 0.66). These values support the relevance of clear flood-risk communication within the sample. They do not demonstrate that the prototype improves preparedness, because the survey measured opinions before completed UAT or prospective use.",
    309: "",
    318: "Responses show that participants obtain flood information through multiple official, media and social channels, while understanding of existing systems is not uniform. The design implication is not to replace those channels but to label source, update time and feed status clearly. FloodSense MY therefore separates official MET Malaysia and JPS context from its classifier-generated estimate.",
    328: "Sixty-two of 76 respondents (81.6%; Wilson 95% CI 71.4%–88.7%) considered advance flood-risk prediction useful, and dashboard usefulness averaged 4.55 (SD 0.57). Forty-five respondents answered that earlier prediction could reduce impacts, 27 selected 'Maybe' and four selected 'No'. These results support perceived usefulness, but they are attitudes rather than evidence of operational benefit or improved warning lead time.",
    338: "The results favour interpretable and accessible delivery rather than a bare classifier output. Charts were preferred by 52 of 76 respondents (68.4%), browser access by 41 of 76 (53.9%), and simplicity received a mean rating of 4.57 (SD 0.57). These findings informed the use of charts, location selection, supporting evidence and plain-language disclaimers. They do not establish that the implemented interface is usable; that requires completed UAT.",
    350: "Fifty-seven of 76 respondents (75.0%) considered AI useful for flood-risk assessment, and self-reported confidence averaged 4.70 (SD 0.57). Trust was most frequently associated with government endorsement (46 selections), accurate predictions and understandable levels (40 each), and trusted data sources and frequent updates (36 each). The practical implication is to expose evidence and limitations, not to present the classifier as authoritative or precisely calibrated.",
    358: "The survey produced four defensible design requirements: accessible browser delivery, understandable risk wording, supporting visual evidence, and clear association with trusted official context. FloodSense MY implements these ideas at prototype level, but user acceptance remains pending. Survey self-selection, demographic imbalance, the small convenience sample and the unresolved response-count discrepancy limit external validity.",
    363: "The source-validation workflow inspected 385,728 hourly Open-Meteo records from 2000 to 2010 for Kajang, Klang, Kuala Lumpur and Subang Jaya and 2,083 JPS state/day event records. After time-aware feature construction, 92 warm-up rows were removed, leaving a 385,636-row model matrix with 15 predictors. The positive recorded condition appears in 22,536 rows, or 5.84% of the cleaned data.",
    364: "The dataset is suitable for controlled benchmarking but not for exact flash-flood forecasting. The target is a daily state-level event register repeated across hourly weather observations. It does not identify onset time, station, flood depth or river threshold, and the features omit drainage, terrain, river level and discharge. These limitations define the model as an estimate of recorded event conditions.",
    367: "The learning task is binary classification of the recorded state/day event condition. A positive label means that an hourly weather row falls on a state/day recorded as an event; it does not mean that flooding occurred at that exact location and hour. The model output is therefore described as a classifier score or flood-risk model score, not a calibrated real-world probability.",
    369: "Preprocessing validated schema, timestamps, duplicates, hourly continuity, missing values and rainfall ranges. Features were constructed within each location: 3-, 6-, 12- and 24-hour rainfall accumulations and 1-, 3- and 6-hour rainfall lags, together with current weather variables. The first 23 hours per location lacked a complete history and were removed, producing the final 15-feature matrix.",
    370: "Rows were split chronologically into training (2000-01-01 to 2007-09-12; 269,860 rows), validation (2007-09-13 to 2009-05-07; 57,888 rows) and test (2009-05-08 to 2010-12-31; 57,888 rows). Random row splitting was avoided because nearby hours and shared event days could leak across subsets. Class weighting, rather than synthetic resampling, addressed the rare positive condition.",
    372: "Balanced Logistic Regression, balanced Decision Tree, weighted Random Forest and weighted Histogram Gradient Boosting were trained under the same temporal design. Thresholds were selected on validation data, and HGB was chosen because it achieved the highest validation F2 (0.378007) at threshold 0.496077. The difference from Logistic Regression and Random Forest was small, so HGB is not described as universally superior. The held-out test period was used once after selection and was not reused for reselection.",
    375: "Evaluation reported accuracy, precision, recall, F1, F2, ROC-AUC and confusion-matrix counts. F2 was the pre-specified validation criterion because missed positive conditions were treated as more costly, but precision, false-positive rate and false positives per true positive were retained to quantify the false-alarm burden. This prevents a high-recall threshold from being presented as operational success.",
    377: "The implemented application is browser-first and uses FastAPI, Jinja2, HTML, CSS and JavaScript, with Plotly and Leaflet for visualisation. It validates requests, constructs model features, retrieves Open-Meteo weather, displays separate official MET Malaysia and JPS context, and stores optional consent-based subscriptions in SQLite. CSV and JSON files retain research outputs and model metadata.",
    378: "For a prediction request, the application retrieves hourly weather, constructs the deployed artifact's feature row, runs the classifier and returns a score, risk band, supporting weather indicators and disclaimer. Repository inspection shows that this path currently loads a 12-feature Random Forest artifact at threshold 0.194530 rather than the research-selected 15-feature HGB artifact at threshold 0.496077. The implementation works as a prototype, but the mismatch remains unresolved and is reported rather than concealed.",
    380: "The study used an adult questionnaire with informed consent and public environmental datasets. In the application, geolocation is optional, manual location selection remains available, exact browser coordinates are not stored, subscription requires explicit consent, and users can unsubscribe. Only limited subscription data are retained. These controls reduce exposure but do not demonstrate penetration-tested security, production privacy compliance or accessibility conformance.",
    381: "The principal methodological limits are the coarse state/day target, historical 2000–2010 weather period, four-location coverage, class imbalance and missing hydrological, drainage and terrain variables. Evaluation is retrospective, the classifier score is uncalibrated, the survey is not representative, UAT is pending, and the deployed model artifact does not match the research-selected artifact. These constraints define the prototype's evidence boundary.",
    384: "This chapter has documented the completed hybrid methodology: requirements gathering, source validation, time-aware feature engineering, validation-based model selection, held-out testing, FastAPI prototyping and software testing. The approach is academically defensible because it preserves temporal order and reports negative evidence, while the unresolved deployment, UAT and survey issues are carried forward into Chapters 5 and 6.",
    600: "",
}


TABLES = {
    0: [
        ["Included in this project", "Excluded from this project"],
        ["Hourly historical weather and official state/day event labels", "Exact hourly onset, station occurrence, flood depth or river danger level"],
        ["Kajang, Klang, Kuala Lumpur and Subang Jaya", "Nationwide training coverage or station-level calibration"],
        ["Binary event-condition classification with a 15-feature research contract", "Hydrodynamic simulation or complete drainage, terrain and river modelling"],
        ["FastAPI browser prototype with charts, maps and historical exploration", "Native mobile application or enterprise-scale deployment"],
        ["Official MET Malaysia and JPS context displayed separately", "Treating official live feeds as machine-learning inputs"],
        ["Academic decision-support, optional geolocation and consent-based updates", "Official warning, automated evacuation decisions or production-security claims"],
    ],
    6: [
        ["Feature / target group", "Final research contract", "Reason and limitation"],
        ["Current rainfall", "precipitation, rain", "Represents immediate rainfall conditions"],
        ["Accumulations", "rain_3h, rain_6h, rain_12h, rain_24h", "Captures recent rainfall build-up"],
        ["Lags", "rain_lag_1h, rain_lag_3h, rain_lag_6h", "Represents recent temporal history"],
        ["Weather context", "temperature, humidity, pressure, cloud cover, wind speed, shallow soil moisture", "Adds atmospheric context but not drainage, terrain or river state"],
        ["Target", "Binary state/day recorded event condition", "Does not identify exact hourly or station-level flooding"],
    ],
    7: [
        ["Component", "Implemented technology", "Role"],
        ["Data processing", "Python + pandas", "Source validation, transformation and feature engineering"],
        ["Model research", "scikit-learn", "Four-model temporal benchmark and artifact generation"],
        ["Application layer", "FastAPI", "Validation, feature construction, prediction and result handling"],
        ["Presentation layer", "Jinja2, HTML, CSS, JavaScript, Plotly, Leaflet", "Browser pages, charts and maps"],
        ["Storage", "CSV/JSON + SQLite", "Research outputs and optional subscription records"],
        ["External context", "Open-Meteo + data.gov.my", "Weather scoring and separate official MET/JPS information"],
    ],
    8: [
        ["Module", "Main role", "Implemented tools", "Output"],
        ["Presentation", "Renders dashboards, forms, charts and maps", "Jinja2, HTML, CSS, JavaScript, Plotly, Leaflet", "Interactive browser interface"],
        ["Application", "Validates requests, builds features and handles results", "FastAPI and Pydantic", "Validated model and page responses"],
        ["Model and storage", "Loads artifacts and stores research/subscription data", "joblib, CSV, JSON, SQLite", "Model score, metadata and optional records"],
        ["External and optional delivery", "Retrieves weather/official context and sends consent-based updates", "Open-Meteo, data.gov.my, scheduler, SMTP", "Weather evidence, official context and optional email"],
    ],
    9: [
        ["Hybrid phase", "Activities completed", "Output"],
        ["Problem understanding", "Defined an academic recorded-event risk objective and official-warning boundary", "Evidence-bounded aim and scope"],
        ["Data understanding", "Validated weather and state/day event sources and quantified imbalance", "Source and label audit"],
        ["Data preparation", "Aligned labels and engineered accumulations and lags by location", "385,636-row, 15-feature matrix"],
        ["Modelling and evaluation", "Compared four classifiers using temporal validation F2 and held-out testing", "Selected HGB research result and error analysis"],
        ["Prototype design", "Iterated browser flows, terminology, source separation and privacy controls", "FastAPI interface design"],
        ["Deployment-oriented review", "Tested software behaviour and audited artifact consistency", "Working prototype with documented mismatch and limitations"],
    ],
    10: [
        ["Element", "Implemented design and analytical purpose"],
        ["Questionnaire objective", "Elicit public-facing requirements; not used to train or validate the model"],
        ["Instrument", "Eight Google Forms sections covering consent, background, awareness, sources, usefulness, features, AI trust and feedback"],
        ["Analysis and evidence limit", "Frequencies, percentages, selected means/SDs and uncertainty intervals for 76 retained responses; convenience sampling, demographic imbalance and the 77-row Appendix G require cautious interpretation and reconciliation"],
    ],
    11: [
        ["File / component", "Validated role", "Evidence"],
        ["openmeteo_hourly_2000_2010_klang_valley.csv", "Hourly weather source", "385,728 records; four locations; 2000–2010"],
        ["jps_daily_state_labels_2000_2010.csv", "Official state/day event labels", "2,083 state-days; daily rather than station/hour truth"],
        ["cleaned_daily_label_flood_risk.csv", "Final modelling matrix", "385,636 rows; 15 features; 5.84% positive"],
        ["flood_risk_workflow outputs", "Selection and evaluation evidence", "HGB selected at 0.496077 using validation F2"],
    ],
    12: [
        ["Algorithm", "Benchmark role", "Reason for inclusion"],
        ["Logistic Regression (balanced)", "Transparent linear baseline", "Tests whether a simple weighted boundary is sufficient"],
        ["Decision Tree (balanced)", "Simple nonlinear baseline", "Provides an interpretable single-tree comparator"],
        ["Random Forest (class weight 1:20)", "Bagged ensemble comparator", "Represents nonlinear interactions and an existing deployment artifact family"],
        ["Histogram Gradient Boosting (weighted)", "Boosting ensemble comparator", "Selected only because it achieved the highest validation F2"],
        ["LSTM", "Not benchmarked", "Deferred because the state/day target does not support a defensible sequence-to-onset claim"],
    ],
}


def build_report_gantt(source, output):
    workbook = load_workbook(source, data_only=True, read_only=True)
    rows = list(workbook["Schedule Data"].iter_rows(min_row=2, values_only=True))
    items = [
        {
            "task": str(task),
            "start": start,
            "end": end,
            "status": str(status),
        }
        for task, start, end, status, _ in rows
        if task and isinstance(start, datetime) and isinstance(end, datetime)
    ]

    width, height = 2400, 3100
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    regular_path = "/System/Library/Fonts/Supplemental/Arial.ttf"
    bold_path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
    regular = ImageFont.truetype(regular_path, 30)
    small = ImageFont.truetype(regular_path, 25)
    bold = ImageFont.truetype(bold_path, 31)
    title = ImageFont.truetype(bold_path, 48)
    legend_font = ImageFont.truetype(regular_path, 26)

    navy, grid, text_color = "#17365D", "#D9E2F3", "#1F2937"
    colors = {
        "Completed": "#16A34A",
        "In Progress": "#2563EB",
        "Planned": "#64748B",
        "Pending": "#D97706",
    }
    draw.text((120, 55), "FloodSense MY Final Year Project Timeline", font=title, fill=navy)
    legend_x = 120
    for label in ["Completed", "In Progress", "Planned", "Pending"]:
        draw.rounded_rectangle((legend_x, 130, legend_x + 40, 170), radius=7, fill=colors[label])
        draw.text((legend_x + 52, 132), label, font=legend_font, fill=text_color)
        legend_x += 330

    def panel(y_top, panel_title, subset, start_date, end_date, row_height):
        left, label_width, right = 120, 760, 2280
        timeline_left = left + label_width
        timeline_width = right - timeline_left
        header_height = 92
        draw.rounded_rectangle((left, y_top, right, y_top + 58), radius=10, fill=navy)
        draw.text((left + 20, y_top + 11), panel_title, font=bold, fill="white")
        grid_top = y_top + 58
        total_days = max(1, (end_date - start_date).days)

        cursor = datetime(start_date.year, start_date.month, 1)
        if cursor < start_date:
            cursor = datetime(cursor.year + (cursor.month == 12), 1 if cursor.month == 12 else cursor.month + 1, 1)
        month_marks = [start_date]
        while cursor < end_date:
            month_marks.append(cursor)
            cursor = datetime(cursor.year + (cursor.month == 12), 1 if cursor.month == 12 else cursor.month + 1, 1)
        month_marks.append(end_date + timedelta(days=1))

        draw.rectangle((left, grid_top, right, grid_top + header_height), fill="#EFF6FF", outline=grid)
        draw.text((left + 18, grid_top + 27), "Task", font=bold, fill=navy)
        for a, b in zip(month_marks[:-1], month_marks[1:]):
            x1 = timeline_left + int(((a - start_date).days / total_days) * timeline_width)
            x2 = timeline_left + int(((b - start_date).days / total_days) * timeline_width)
            draw.line((x1, grid_top, x1, grid_top + header_height + len(subset) * row_height), fill=grid, width=2)
            label = a.strftime("%b %Y")
            box = draw.textbbox((0, 0), label, font=small)
            draw.text(((x1 + x2 - (box[2] - box[0])) / 2, grid_top + 30), label, font=small, fill=navy)

        for index, item in enumerate(subset):
            y1 = grid_top + header_height + index * row_height
            y2 = y1 + row_height
            is_phase = item["task"].isupper() or item["task"].startswith("CHAPTER") or item["task"].startswith("PART")
            if is_phase:
                draw.rectangle((left, y1, right, y2), fill="#F1F5F9")
            draw.line((left, y2, right, y2), fill=grid, width=2)
            task = shorten(item["task"], width=46, placeholder="…")
            draw.text((left + 16, y1 + 15), task, font=bold if is_phase else regular, fill=navy if is_phase else text_color)
            bar_start = max(item["start"], start_date)
            bar_end = min(item["end"] + timedelta(days=1), end_date + timedelta(days=1))
            x1 = timeline_left + int(((bar_start - start_date).days / total_days) * timeline_width)
            x2 = timeline_left + int(((bar_end - start_date).days / total_days) * timeline_width)
            x2 = max(x2, x1 + 10)
            draw.rounded_rectangle((x1, y1 + 12, x2, y2 - 12), radius=8, fill=colors.get(item["status"], "#64748B"))
        draw.rectangle((left, grid_top, right, grid_top + header_height + len(subset) * row_height), outline=navy, width=3)
        draw.line((timeline_left, grid_top, timeline_left, grid_top + header_height + len(subset) * row_height), fill=navy, width=3)

    panel(220, "Part 1 — Investigation Report", items[:13], datetime(2026, 1, 26), datetime(2026, 4, 17), 70)
    panel(1390, "Part 2 — System and Final Report", items[13:], datetime(2026, 4, 5), datetime(2026, 9, 6), 62)
    draw.text((120, 3000), "Status reflects available project evidence. UAT and deployment alignment remain pending until completed evidence is available.", font=legend_font, fill="#475569")
    image.save(output, quality=95)


def replace_cached_text(document, replacements):
    for node in document.element.body.xpath(".//w:t"):
        if node.text:
            for old, new in replacements.items():
                if old in node.text:
                    node.text = node.text.replace(old, new)


def replace_paragraph(paragraph, text):
    p = paragraph._p
    p_pr = deepcopy(p.pPr) if p.pPr is not None else None
    for child in list(p):
        p.remove(child)
    if p_pr is not None:
        p.append(p_pr)
    if text:
        run = paragraph.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)


def set_cell_text(cell, text, bold=False):
    cell.text = text
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for paragraph in cell.paragraphs:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in paragraph.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(10)
            run.bold = bold
            run.font.color.rgb = RGBColor(0, 0, 0)


def replace_image_blob(document, relationship_id, image_path):
    part = document.part.related_parts[relationship_id]
    part._blob = image_path.read_bytes()


def add_row_control(row, name):
    tr_pr = row._tr.get_or_add_trPr()
    tag = qn(f"w:{name}")
    if tr_pr.find(tag) is None:
        tr_pr.append(OxmlElement(f"w:{name}"))


def enable_field_updates(document):
    settings = document.settings._element
    update = settings.find(qn("w:updateFields"))
    if update is None:
        update = OxmlElement("w:updateFields")
        settings.append(update)
    update.set(qn("w:val"), "true")


def build_respondent_table_images(rows, output_dir, rows_per_page=20):
    regular_path = "/System/Library/Fonts/Supplemental/Times New Roman.ttf"
    bold_path = "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"
    regular = ImageFont.truetype(regular_path, 38)
    bold = ImageFont.truetype(bold_path, 40)
    widths = [150, 350, 480, 650, 590]
    x0, y0, row_height = 90, 80, 94
    image_width = x0 * 2 + sum(widths)
    output_paths = []
    header, data_rows = rows[0], rows[1:]

    for page_index, start in enumerate(range(0, len(data_rows), rows_per_page), 1):
        chunk = data_rows[start : start + rows_per_page]
        image_height = y0 * 2 + (len(chunk) + 1) * row_height
        image = Image.new("RGB", (image_width, image_height), "white")
        draw = ImageDraw.Draw(image)
        all_rows = [header] + chunk
        for row_index, values in enumerate(all_rows):
            y1 = y0 + row_index * row_height
            y2 = y1 + row_height
            x = x0
            for column_index, (value, column_width) in enumerate(zip(values, widths)):
                fill = "#D9EAF7" if row_index == 0 else ("#FFFFFF" if row_index % 2 else "#F8FAFC")
                draw.rectangle((x, y1, x + column_width, y2), fill=fill, outline="#1F2937", width=3)
                font = bold if row_index == 0 else regular
                label = str(value)
                box = draw.textbbox((0, 0), label, font=font)
                draw.text(
                    (x + (column_width - (box[2] - box[0])) / 2, y1 + (row_height - (box[3] - box[1])) / 2 - 5),
                    label,
                    font=font,
                    fill="#111827",
                )
                x += column_width
        path = output_dir / f"FloodSense_MY_Respondent_Profile_{page_index}.jpg"
        image.save(path, quality=95, subsampling=0)
        output_paths.append(path)
    return output_paths


def replace_table_with_images(document, table, image_paths):
    table_element = table._tbl
    parent = table_element.getparent()
    position = parent.index(table_element)
    for index, image_path in enumerate(image_paths):
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.add_run().add_picture(str(image_path), width=Inches(6.35))
        for doc_properties in paragraph._p.xpath(".//wp:docPr"):
            doc_properties.set("descr", f"Respondent demographic profile, part {index + 1}")
        parent.insert(position, paragraph._p)
        position += 1
        if index < len(image_paths) - 1:
            page_break = document.add_paragraph()
            page_break.add_run().add_break(WD_BREAK.PAGE)
            parent.insert(position, page_break._p)
            position += 1
    parent.remove(table_element)


def main():
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    if not GANTT_SOURCE.exists():
        raise FileNotFoundError(GANTT_SOURCE)
    build_report_gantt(GANTT_SOURCE, GANTT)

    doc = Document(SOURCE)
    if len(doc.paragraphs) != 715 or len(doc.tables) != 37:
        raise RuntimeError("Unexpected source document structure; refusing an unsafe edit")

    for index, text in PARAGRAPHS.items():
        replace_paragraph(doc.paragraphs[index], text)

    replace_cached_text(
        doc,
        {
            "Proposed system modules": "Implemented system modules",
            "Conceptual architecture of the proposed prototype": "Conceptual architecture used to guide implementation",
            "Project plan aligned to the current project workflow": "Original investigation-report project plan",
            "Flood-related measurements relevant to the proposed project": "Flood-related measurements relevant to the project",
            "Selected Malayisan-related works relevant to the proposed project": "Selected Malaysian studies relevant to the project",
            "Selected oversea-related works relevant to the proposed project": "Selected international works relevant to the project",
            "Proposed features and target structure for the initial prototype": "Final research features and target structure",
            "Proposed technical stack for the current IR scope": "Implemented technical stack",
            "Proposed prototype modules and their roles": "Implemented prototype modules and their roles",
            "Questionnaire planning": "Questionnaire design and analytical scope",
            "Current prepared dataset components used for the prototype direction": "Validated dataset components",
            "Candidate algorithms and their role in the planned benchmark": "Algorithms included in the benchmark",
        },
    )

    for table_index, rows in TABLES.items():
        table = doc.tables[table_index]
        if len(table.rows) != len(rows) or len(table.columns) != len(rows[0]):
            raise RuntimeError(f"Unexpected geometry for table {table_index}")
        for row_index, values in enumerate(rows):
            for column_index, value in enumerate(values):
                set_cell_text(table.cell(row_index, column_index), value, bold=row_index == 0)
            add_row_control(table.rows[row_index], "cantSplit")

    # Replace the obsolete investigation-stage Gantt image with the already-created
    # full project timeline while preserving its existing caption and drawing size.
    gantt_paragraph = doc.paragraphs[703]
    blips = gantt_paragraph._p.xpath(".//a:blip")
    if len(blips) != 1 or blips[0].get(qn("r:embed")) != "rId107":
        raise RuntimeError("Could not safely locate Appendix F Gantt image")
    replace_image_blob(doc, "rId107", GANTT)
    width_emu, height_emu = int(Inches(5.55)), int(Inches(7.4))
    for extent in gantt_paragraph._p.xpath(".//wp:extent | .//a:xfrm/a:ext"):
        extent.set("cx", str(width_emu))
        extent.set("cy", str(height_emu))

    # Keep the 77 appendix rows because the report explicitly says reconciliation is
    # still required; fix only the table pagination and readability.
    respondent_table = doc.tables[36]
    respondent_table.autofit = False
    add_row_control(respondent_table.rows[0], "tblHeader")
    for row_index, row in enumerate(respondent_table.rows):
        values = [cell.text.strip() for cell in row.cells]
        for column_index, value in enumerate(values):
            set_cell_text(row.cells[column_index], value, bold=row_index == 0)
        add_row_control(row, "cantSplit")
        row.height = Pt(21)
        row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                paragraph.paragraph_format.space_after = Pt(0)
                for run in paragraph.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(9)
                    run.font.color.rgb = RGBColor(0, 0, 0)

    widths = [Inches(0.45), Inches(1.05), Inches(1.45), Inches(1.85), Inches(1.85)]
    for row in respondent_table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = width

    respondent_rows = [[cell.text.strip() for cell in row.cells] for row in respondent_table.rows]
    respondent_rows[0][3] = "Occupation"
    respondent_images = build_respondent_table_images(respondent_rows, OUTPUT.parent)
    replace_table_with_images(doc, respondent_table, respondent_images)
    enable_field_updates(doc)
    doc.core_properties.title = "FloodSense MY Final Year Project Report"
    doc.core_properties.subject = "Machine-learning flood-risk assessment prototype for Klang Valley"
    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()

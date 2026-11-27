from flask import Flask, render_template, request, jsonify
import pandas as pd
import numpy as np
import os
import re

from pgmpy.models import DiscreteBayesianNetwork
from pgmpy.estimators import BayesianEstimator
from pgmpy.inference import VariableElimination


app = Flask(__name__)

DATASET_PATH = os.path.join("dataset", "heart_disease.csv")


# ============================================================
# DATASET COLUMN DETECTION
# ============================================================

def clean_name(name):
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def find_column(df, candidates):
    cleaned = {clean_name(c): c for c in df.columns}

    for candidate in candidates:
        key = clean_name(candidate)
        if key in cleaned:
            return cleaned[key]

    for c in df.columns:
        cc = clean_name(c)
        for candidate in candidates:
            if clean_name(candidate) in cc:
                return c

    return None


# ============================================================
# LOAD DATA
# ============================================================

if not os.path.exists(DATASET_PATH):
    raise FileNotFoundError(
        "heart_disease.csv was not found inside the dataset folder."
    )

raw_df = pd.read_csv(DATASET_PATH)

raw_df.columns = [str(c).strip() for c in raw_df.columns]


# ============================================================
# IDENTIFY DATASET COLUMNS
# ============================================================

COLUMN_MAP = {
    "age": find_column(
        raw_df,
        ["age"]
    ),

    "sex": find_column(
        raw_df,
        ["sex", "gender"]
    ),

    "cp": find_column(
        raw_df,
        ["cp", "chestpain", "chest_pain", "chest pain"]
    ),

    "trestbps": find_column(
        raw_df,
        ["trestbps", "restingbp", "restingbloodpressure",
         "bloodpressure", "resting blood pressure"]
    ),

    "chol": find_column(
        raw_df,
        ["chol", "cholesterol"]
    ),

    "fbs": find_column(
        raw_df,
        ["fbs", "fastingbloodsugar", "fasting blood sugar"]
    ),

    "restecg": find_column(
        raw_df,
        ["restecg", "restingecg", "resting_ecg", "resting ecg"]
    ),

    "thalach": find_column(
        raw_df,
        ["thalach", "maxheartrate", "maximumheartrate",
         "heart_rate", "heartrate"]
    ),

    "exang": find_column(
        raw_df,
        ["exang", "exerciseangina", "exercise_angina",
         "exercise angina"]
    ),

    "oldpeak": find_column(
        raw_df,
        ["oldpeak", "stdepression", "st_depression"]
    ),

    "ca": find_column(
        raw_df,
        ["ca", "majorvessels", "major_vessels",
         "numberofmajorvessels"]
    ),

    "thal": find_column(
        raw_df,
        ["thal", "thalassemia"]
    ),

    "target": find_column(
        raw_df,
        [
            "target",
            "heartdisease",
            "heart_disease",
            "heart disease",
            "diagnosis",
            "condition",
            "output",
            "label"
        ]
    )
}


# If target cannot be detected, use the last column.
if COLUMN_MAP["target"] is None:
    COLUMN_MAP["target"] = raw_df.columns[-1]


# ============================================================
# PREPROCESSING
# ============================================================

def numeric_series(df, column):
    return pd.to_numeric(df[column], errors="coerce")


def binary_target(series):
    numeric = pd.to_numeric(series, errors="coerce")

    if numeric.notna().sum() > 0:
        unique = sorted(numeric.dropna().unique())

        if len(unique) == 2:
            return numeric.map({
                unique[0]: 0,
                unique[1]: 1
            })

        return numeric.apply(
            lambda x: 0 if x == 0 else 1
        )

    text = series.astype(str).str.lower().str.strip()

    negative = {
        "0",
        "no",
        "negative",
        "normal",
        "healthy",
        "absent",
        "false"
    }

    return text.apply(
        lambda x: 0 if x in negative else 1
    )


def create_model_dataframe(df):
    data = pd.DataFrame(index=df.index)

    # AGE
    if COLUMN_MAP["age"]:
        age = numeric_series(df, COLUMN_MAP["age"])
        data["AgeGroup"] = pd.cut(
            age,
            bins=[-np.inf, 39, 59, np.inf],
            labels=["Young", "Middle", "Senior"]
        ).astype(object)
    else:
        data["AgeGroup"] = "Middle"

    # SEX
    if COLUMN_MAP["sex"]:
        sex = pd.to_numeric(
            df[COLUMN_MAP["sex"]],
            errors="coerce"
        )

        data["Sex"] = sex.map({
            0: "Female",
            1: "Male"
        }).fillna(
            df[COLUMN_MAP["sex"]].astype(str)
        )
    else:
        data["Sex"] = "Unknown"

    # CHEST PAIN
    if COLUMN_MAP["cp"]:
        cp = pd.to_numeric(
            df[COLUMN_MAP["cp"]],
            errors="coerce"
        )

        data["ChestPain"] = cp.fillna(0).astype(int).astype(str)
    else:
        data["ChestPain"] = "0"

    # BLOOD PRESSURE
    if COLUMN_MAP["trestbps"]:
        bp = numeric_series(df, COLUMN_MAP["trestbps"])

        data["BloodPressure"] = pd.cut(
            bp,
            bins=[-np.inf, 119, 139, np.inf],
            labels=["Normal", "Elevated", "High"]
        ).astype(object)
    else:
        data["BloodPressure"] = "Normal"

    # CHOLESTEROL
    if COLUMN_MAP["chol"]:
        chol = numeric_series(df, COLUMN_MAP["chol"])

        data["Cholesterol"] = pd.cut(
            chol,
            bins=[-np.inf, 199, 239, np.inf],
            labels=["Normal", "Borderline", "High"]
        ).astype(object)
    else:
        data["Cholesterol"] = "Normal"

    # FASTING BLOOD SUGAR
    if COLUMN_MAP["fbs"]:
        fbs = pd.to_numeric(
            df[COLUMN_MAP["fbs"]],
            errors="coerce"
        )

        data["FastingSugar"] = fbs.map({
            0: "Normal",
            1: "High"
        }).fillna("Normal")
    else:
        data["FastingSugar"] = "Normal"

    # RESTING ECG
    if COLUMN_MAP["restecg"]:
        ecg = pd.to_numeric(
            df[COLUMN_MAP["restecg"]],
            errors="coerce"
        )

        data["RestingECG"] = ecg.fillna(0).astype(int).astype(str)
    else:
        data["RestingECG"] = "0"

    # HEART RATE
    if COLUMN_MAP["thalach"]:
        hr = numeric_series(df, COLUMN_MAP["thalach"])

        data["HeartRate"] = pd.cut(
            hr,
            bins=[-np.inf, 99, 139, np.inf],
            labels=["Low", "Normal", "High"]
        ).astype(object)
    else:
        data["HeartRate"] = "Normal"

    # EXERCISE ANGINA
    if COLUMN_MAP["exang"]:
        ex = pd.to_numeric(
            df[COLUMN_MAP["exang"]],
            errors="coerce"
        )

        data["ExerciseAngina"] = ex.map({
            0: "No",
            1: "Yes"
        }).fillna("No")
    else:
        data["ExerciseAngina"] = "No"

    # OLDPEAK
    if COLUMN_MAP["oldpeak"]:
        old = numeric_series(df, COLUMN_MAP["oldpeak"])

        data["OldPeak"] = pd.cut(
            old,
            bins=[-np.inf, 0.9, np.inf],
            labels=["Low", "High"]
        ).astype(object)
    else:
        data["OldPeak"] = "Low"

    # MAJOR VESSELS
    if COLUMN_MAP["ca"]:
        ca = pd.to_numeric(
            df[COLUMN_MAP["ca"]],
            errors="coerce"
        )

        data["MajorVessels"] = ca.fillna(0).astype(int).astype(str)
    else:
        data["MajorVessels"] = "0"

    # THALASSEMIA
    if COLUMN_MAP["thal"]:
        thal = pd.to_numeric(
            df[COLUMN_MAP["thal"]],
            errors="coerce"
        )

        data["Thalassemia"] = thal.fillna(0).astype(int).astype(str)
    else:
        data["Thalassemia"] = "0"

    # TARGET
    target_column = COLUMN_MAP["target"]

    data["HeartDisease"] = binary_target(
        df[target_column]
    )

    data["HeartDisease"] = (
        data["HeartDisease"]
        .fillna(0)
        .astype(int)
        .astype(str)
    )

    # Remove missing rows
    data = data.dropna().reset_index(drop=True)

    # Convert categorical columns to strings
    for column in data.columns:
        data[column] = data[column].astype(str)

    return data


model_df = create_model_dataframe(raw_df)


# ============================================================
# BAYESIAN NETWORK STRUCTURE
# ============================================================

edges = [

    # Demographic relationships
    ("AgeGroup", "BloodPressure"),
    ("AgeGroup", "Cholesterol"),

    # Clinical relationships
    ("ChestPain", "ExerciseAngina"),
    ("HeartRate", "ExerciseAngina"),

    # Evidence → disease
    ("ChestPain", "HeartDisease"),
    ("BloodPressure", "HeartDisease"),
    ("Cholesterol", "HeartDisease"),
    ("HeartRate", "HeartDisease"),
    ("ExerciseAngina", "HeartDisease"),
    ("OldPeak", "HeartDisease"),
    ("MajorVessels", "HeartDisease"),
    ("Thalassemia", "HeartDisease"),
    ("FastingSugar", "HeartDisease"),
    ("RestingECG", "HeartDisease")
]


# ============================================================
# BUILD + LEARN BAYESIAN NETWORK
# ============================================================

model = DiscreteBayesianNetwork(edges)

model.fit(
    model_df,
    estimator=BayesianEstimator,
    prior_type="BDeu",
    equivalent_sample_size=10,
    n_jobs=1
)


inference = VariableElimination(model)


# ============================================================
# STATES
# ============================================================

STATES = {}

for column in model_df.columns:
    STATES[column] = sorted(
        model_df[column].astype(str).unique().tolist()
    )


# ============================================================
# DATASET STATISTICS
# ============================================================

total_records = len(model_df)

disease_count = (
    model_df["HeartDisease"] == "1"
).sum()

healthy_count = (
    model_df["HeartDisease"] == "0"
).sum()

dataset_info = {
    "records": total_records,
    "features": len(model_df.columns) - 1,
    "classes": 2,
    "disease": int(disease_count),
    "healthy": int(healthy_count)
}


# ============================================================
# DEFAULT PATIENT
# ============================================================

DEFAULT_PATIENT = {
    "AgeGroup": STATES["AgeGroup"][0],
    "Sex": STATES["Sex"][0],
    "ChestPain": STATES["ChestPain"][0],
    "BloodPressure": STATES["BloodPressure"][0],
    "Cholesterol": STATES["Cholesterol"][0],
    "FastingSugar": STATES["FastingSugar"][0],
    "RestingECG": STATES["RestingECG"][0],
    "HeartRate": STATES["HeartRate"][0],
    "ExerciseAngina": STATES["ExerciseAngina"][0],
    "OldPeak": STATES["OldPeak"][0],
    "MajorVessels": STATES["MajorVessels"][0],
    "Thalassemia": STATES["Thalassemia"][0]
}


# ============================================================
# BAYESIAN PREDICTION
# ============================================================

def predict_patient(evidence):

    safe_evidence = {}

    for key, value in evidence.items():
        if key in STATES and str(value) in STATES[key]:
            safe_evidence[key] = str(value)

    query = inference.query(
        variables=["HeartDisease"],
        evidence=safe_evidence,
        show_progress=False
    )

    state_names = list(
        query.state_names["HeartDisease"]
    )

    probabilities = query.values.tolist()

    probability_map = {
        state: float(prob)
        for state, prob in zip(
            state_names,
            probabilities
        )
    }

    disease_probability = (
        probability_map.get("1", 0) * 100
    )

    healthy_probability = (
        probability_map.get("0", 0) * 100
    )

    result = (
        "Disease"
        if disease_probability >= healthy_probability
        else "No Disease"
    )

    return {
        "disease_probability": round(
            disease_probability, 2
        ),
        "healthy_probability": round(
            healthy_probability, 2
        ),
        "result": result,
        "evidence_count": len(safe_evidence)
    }


# ============================================================
# ROUTES
# ============================================================

@app.route("/")
def home():

    preview = model_df.head(8).to_dict(
        orient="records"
    )

    network_edges = [
        {
            "source": source,
            "target": target
        }
        for source, target in edges
    ]

    return render_template(
        "index.html",
        dataset=dataset_info,
        states=STATES,
        default_patient=DEFAULT_PATIENT,
        preview=preview,
        network_edges=network_edges
    )


@app.route("/predict", methods=["POST"])
def predict():

    data = request.get_json()

    if not data:
        return jsonify({
            "error": "No patient data received."
        }), 400

    result = predict_patient(data)

    return jsonify(result)


@app.route("/dataset")
def dataset():

    preview = model_df.head(15).to_dict(
        orient="records"
    )

    return jsonify({
        "info": dataset_info,
        "columns": list(model_df.columns),
        "preview": preview
    })


@app.route("/network")
def network():

    return jsonify({
        "nodes": list(model.nodes()),
        "edges": [
            {
                "source": source,
                "target": target
            }
            for source, target in edges
        ]
    })


@app.route("/health")
def health():

    return jsonify({
        "status": "Bayesian Engine Online",
        "records": total_records,
        "model": "Discrete Bayesian Network"
    })


# ============================================================
# RUN APPLICATION
# ============================================================

if __name__ == "__main__":
    print("\n==============================================")
    print("        BAYESCARE X")
    print(" Intelligent Bayesian Patient Prediction")
    print("==============================================")
    print(f"Dataset Records : {total_records}")
    print(f"Dataset Features: {len(model_df.columns) - 1}")
    print("Bayesian Engine : ONLINE")
    print("Server          : http://127.0.0.1:5000")
    print("==============================================\n")

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )
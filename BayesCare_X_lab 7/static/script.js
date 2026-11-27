let probabilityChart = null;

let previousProbability = null;


// ============================================================
// GET PATIENT DATA
// ============================================================

function getPatientData() {

    const fields = [
        "AgeGroup",
        "Sex",
        "ChestPain",
        "BloodPressure",
        "Cholesterol",
        "FastingSugar",
        "RestingECG",
        "HeartRate",
        "ExerciseAngina",
        "OldPeak",
        "MajorVessels",
        "Thalassemia"
    ];

    const data = {};

    fields.forEach(field => {

        data[field] =
            document.getElementById(field).value;

    });

    return data;
}


// ============================================================
// ANALYZE PATIENT
// ============================================================

async function analyzePatient() {

    const button =
        document.querySelector(".primary-button");

    button.disabled = true;

    button.querySelector("span").textContent =
        "RUNNING BAYESIAN INFERENCE...";


    try {

        const patientData = getPatientData();

        const response = await fetch("/predict", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(patientData)

        });


        const result = await response.json();


        if (result.error) {
            alert(result.error);
            return;
        }


        updateDashboard(result);

    }

    catch (error) {

        console.error(error);

        alert(
            "Unable to connect to the Bayesian engine."
        );

    }

    finally {

        button.disabled = false;

        button.querySelector("span").textContent =
            "RUN BAYESIAN ANALYSIS";

    }

}


// ============================================================
// UPDATE DASHBOARD
// ============================================================

function updateDashboard(result) {

    const disease =
        result.disease_probability;

    const healthy =
        result.healthy_probability;


    animateNumber(
        "probability",
        disease,
        "%"
    );


    document.getElementById(
        "diseaseProbability"
    ).textContent =
        disease.toFixed(1) + "%";


    document.getElementById(
        "healthyProbability"
    ).textContent =
        healthy.toFixed(1) + "%";


    document.getElementById(
        "diseaseBar"
    ).style.width =
        disease + "%";


    document.getElementById(
        "healthyBar"
    ).style.width =
        healthy + "%";


    document.getElementById(
        "prediction"
    ).textContent =
        result.result;


    document.getElementById(
        "posteriorValue"
    ).textContent =
        disease.toFixed(1) + "%";


    document.getElementById(
        "evidenceValue"
    ).textContent =
        result.evidence_count;


    document.getElementById(
        "whatIfProbability"
    ).textContent =
        disease.toFixed(1) + "%";


    const predictionText =
        result.result === "Disease"
            ? "The supplied evidence produces a higher posterior probability for the disease class."
            : "The supplied evidence produces a higher posterior probability for the no disease class.";


    document.getElementById(
        "predictionText"
    ).textContent =
        predictionText;


    document.getElementById(
        "explanationText"
    ).textContent =
        `The Bayesian Network updated the disease probability using ${result.evidence_count} observed patient variables.`;


    document.getElementById(
        "insightTitle"
    ).textContent =
        result.result === "Disease"
            ? "Disease probability dominates"
            : "No disease probability dominates";


    document.getElementById(
        "insightDescription"
    ).textContent =
        `Posterior distribution: ${disease.toFixed(1)}% disease and ${healthy.toFixed(1)}% no disease. The result represents probabilistic model output, not a medical diagnosis.`;


    updateGauge(disease);

    updateChart(disease, healthy);

    updatePrior(disease);

    updateWhatIf(disease);

}


// ============================================================
// GAUGE
// ============================================================

function updateGauge(probability) {

    const circle =
        document.getElementById(
            "gaugeProgress"
        );


    const circumference = 552;

    const offset =
        circumference -
        (probability / 100) *
        circumference;


    circle.style.strokeDashoffset =
        offset;

}


// ============================================================
// ANIMATE NUMBER
// ============================================================

function animateNumber(
    elementId,
    target,
    suffix
) {

    const element =
        document.getElementById(elementId);

    const duration = 800;

    const start = performance.now();


    function update(time) {

        const progress =
            Math.min(
                (time - start) / duration,
                1
            );


        const value =
            target * progress;


        element.textContent =
            value.toFixed(1) + suffix;


        if (progress < 1) {

            requestAnimationFrame(update);

        }

    }


    requestAnimationFrame(update);

}


// ============================================================
// PRIOR
// ============================================================

function updatePrior(probability) {

    const prior =
        probability > 50
            ? probability - 8
            : probability + 8;


    document.getElementById(
        "priorValue"
    ).textContent =
        Math.max(
            1,
            Math.min(
                99,
                prior
            )
        ).toFixed(1) + "%";

}


// ============================================================
// WHAT IF
// ============================================================

function updateWhatIf(current) {

    const indicator =
        document.getElementById(
            "changeIndicator"
        );


    if (previousProbability === null) {

        indicator.textContent =
            "Initial analysis";

    }

    else {

        const difference =
            current -
            previousProbability;


        if (difference > 0) {

            indicator.textContent =
                `↑ ${difference.toFixed(1)}% from previous`;

        }

        else if (difference < 0) {

            indicator.textContent =
                `↓ ${Math.abs(difference).toFixed(1)}% from previous`;

        }

        else {

            indicator.textContent =
                "No probability change";

        }

    }


    previousProbability = current;

}


// ============================================================
// CHART
// ============================================================

function updateChart(
    disease,
    healthy
) {

    const ctx =
        document.getElementById(
            "probabilityChart"
        );


    if (probabilityChart) {

        probabilityChart.destroy();

    }


    probabilityChart =
        new Chart(
            ctx,
            {

                type: "doughnut",

                data: {

                    labels: [
                        "Disease",
                        "No Disease"
                    ],

                    datasets: [
                        {

                            data: [
                                disease,
                                healthy
                            ],

                            backgroundColor: [
                                "#7c5cff",
                                "#20d9ff"
                            ],

                            borderWidth: 0,

                            hoverOffset: 10

                        }
                    ]

                },

                options: {

                    responsive: true,

                    maintainAspectRatio: false,

                    plugins: {

                        legend: {

                            position: "bottom",

                            labels: {

                                color: "#aeb6c9",

                                padding: 20

                            }

                        }

                    },

                    cutout: "70%"

                }

            }

        );

}


// ============================================================
// LOAD DATASET
// ============================================================

async function loadDataset() {

    try {

        const response =
            await fetch("/dataset");

        const data =
            await response.json();


        const columns =
            data.columns.slice(
                0,
                6
            );


        const head =
            document.getElementById(
                "tableHead"
            );


        const body =
            document.getElementById(
                "tableBody"
            );


        head.innerHTML = "";

        body.innerHTML = "";


        columns.forEach(column => {

            const th =
                document.createElement("th");

            th.textContent =
                column;

            head.appendChild(th);

        });


        data.preview.forEach(row => {

            const tr =
                document.createElement("tr");


            columns.forEach(column => {

                const td =
                    document.createElement("td");

                td.textContent =
                    row[column];

                tr.appendChild(td);

            });


            body.appendChild(tr);

        });

    }

    catch (error) {

        console.error(
            "Dataset loading error:",
            error
        );

    }

}


// ============================================================
// INITIAL LOAD
// ============================================================

document.addEventListener(
    "DOMContentLoaded",
    () => {

        loadDataset();

    }
);
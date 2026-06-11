import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import hashlib
from datetime import datetime

st.set_page_config(
    page_title="Workout Planner Pro",
    page_icon="💪",
    layout="wide"
)

# --------------------
# DARK THEME
# --------------------

st.markdown("""
<style>

.stApp{
background:
linear-gradient(
135deg,
#020617,
#0f172a,
#111827
);
color:white;
}

section[data-testid="stSidebar"]{
background:#0b1120;
}

div[data-testid="metric-container"]{
background:rgba(255,255,255,.05);
backdrop-filter:blur(20px);
border-radius:20px;
padding:18px;
border:1px solid rgba(255,255,255,.08);
box-shadow:
0 8px 30px rgba(0,0,0,.3);
}

h1,h2,h3{
color:#fc4c02;
}

[data-testid="stDataFrame"]{
background:#111827;
border-radius:20px;
}

</style>
""", unsafe_allow_html=True)

# --------------------
# DATABASE
# --------------------

conn = sqlite3.connect(
    "fitness.db",
    check_same_thread=False
)

c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS users(
id INTEGER PRIMARY KEY AUTOINCREMENT,
username TEXT UNIQUE,
password TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS profiles(
user_id INTEGER,
age INTEGER,
gender TEXT,
weight REAL,
height REAL,
units TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS workouts(
user_id INTEGER,
date TEXT,
exercise TEXT,
sets INTEGER,
reps INTEGER,
weight REAL
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS weight_logs(
user_id INTEGER,
date TEXT,
weight REAL
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS reminders(
user_id INTEGER,
reminder_time TEXT
)
""")

conn.commit()

# --------------------
# HELPERS
# --------------------

def hash_password(password):
    return hashlib.sha256(
        password.encode()
    ).hexdigest()

def verify_password(password, hashed):
    return (
        hashlib.sha256(
            password.encode()
        ).hexdigest()
        == hashed
    )

def bmi(weight,height_cm):

    h = height_cm / 100

    return round(
        weight/(h*h),
        2
    )

def bmr(weight,height,age,gender):

    if gender=="Male":
        return round(
            10*weight +
            6.25*height -
            5*age + 5
        )

    return round(
        10*weight +
        6.25*height -
        5*age - 161
    )

def kg_to_lbs(x):
    return round(x*2.20462,2)

def lbs_to_kg(x):
    return round(x/2.20462,2)

# --------------------
# SESSION
# --------------------

if "user" not in st.session_state:
    st.session_state.user = None

# --------------------
# AUTH
# --------------------

if st.session_state.user is None:

    tab1,tab2 = st.tabs(
        ["Login","Register"]
    )

    with tab1:

        st.title("Login")

        username = st.text_input(
            "Username"
        )

        password = st.text_input(
            "Password",
            type="password"
        )

        if st.button("Login"):

            user = c.execute(
                "SELECT * FROM users WHERE username=?",
                (username,)
            ).fetchone()

            if user:

                if verify_password(
                    password,
                    user[2]
                ):

                    st.session_state.user = user

                    st.rerun()

            st.error(
                "Invalid credentials"
            )

    with tab2:

        st.title("Register")

        username = st.text_input(
            "New Username"
        )

        password = st.text_input(
            "New Password",
            type="password"
        )

        if st.button("Register"):

            try:

                c.execute(
                    """
                    INSERT INTO users
                    (username,password)
                    VALUES(?,?)
                    """,
                    (
                        username,
                        hash_password(password)
                    )
                )

                conn.commit()

                st.success(
                    "Account created"
                )

            except:
                st.error(
                    "Username exists"
                )

    st.stop()

# --------------------
# USER
# --------------------

user = st.session_state.get("user")

if user is None:
    st.stop()

user_id = user[0]

# --------------------
# SIDEBAR
# --------------------

st.sidebar.title("Workout Pro")

page = st.sidebar.radio(
    "Menu",
    [
        "Profile",
        "Workout Log",
        "Calendar",
        "Progress",
        "BMI Center",
        "Reminders",
        "Dashboard"
    ]
)

if st.sidebar.button("Logout"):
    st.session_state.user = None
    st.rerun()

# --------------------
# PROFILE
# --------------------

if page=="Profile":

    st.title("Profile")

    age = st.number_input(
        "Age",
        10,
        100,
        20
    )

    gender = st.selectbox(
        "Gender",
        ["Male","Female"]
    )

    weight = st.number_input(
        "Weight",
        30.0,
        300.0,
        70.0
    )

    height = st.number_input(
        "Height (cm)",
        100.0,
        250.0,
        170.0
    )

    units = st.selectbox(
    "Measurement System",
    [
        "Metric (kg/cm)",
        "Imperial (lb/ft)"
    ]
)

    if st.button("Save Profile"):

        c.execute(
            "DELETE FROM profiles WHERE user_id=?",
            (user_id,)
        )

        c.execute(
            """
            INSERT INTO profiles
            VALUES(?,?,?,?,?,?)
            """,
            (
                user_id,
                age,
                gender,
                weight,
                height,
                units
            )
        )

        conn.commit()

        st.success("Saved")

# --------------------
# DASHBOARD
# --------------------

elif page=="Dashboard":

    st.title("Dashboard")

    profile = pd.read_sql_query(
        f"""
        SELECT * FROM profiles
        WHERE user_id={user_id}
        """,
        conn
    )

    if profile.empty:

        st.warning(
            "Complete profile first"
        )

    else:

        p = profile.iloc[0]

        bmi_val = bmi(
            p["weight"],
            p["height"]
        )

        if bmi_val < 18.5:
           st.warning("Underweight")

        elif bmi_val < 25:
           st.success("Healthy")

        elif bmi_val < 30:
            st.warning("Overweight")

        else:
            st.error("Obese")

        bmr_val = bmr(
            p["weight"],
            p["height"],
            p["age"],
            p["gender"]
        )

        tdee = int(
            bmr_val * 1.55
        )

        c1,c2,c3,c4 = st.columns(4)

        c1.metric(
            "Weight",
            f"{p['weight']}"
        )

        c2.metric(
            "BMI",
            bmi_val
        )

        c3.metric(
            "BMR",
            bmr_val
        )

        c4.metric(
            "Calories",
            tdee
        )

        workouts = pd.read_sql_query(
            f"""
            SELECT *
            FROM workouts
            WHERE user_id={user_id}
            """,
            conn
        )

        if not workouts.empty:

            workouts["volume"] = (
                workouts["sets"]
                *
                workouts["reps"]
                *
                workouts["weight"]
            )

            total_volume = int(
                workouts["volume"].sum()
            )

            workout_days = len(
                workouts["date"].unique()
            )

            c5,c6,c7 = st.columns(3)

            c5.metric(
                "Workout Days",
                workout_days
            )

            c6.metric(
                "Total Volume",
                f"{total_volume:,}"
            )

            c7.metric(
                "Exercises",
                workouts["exercise"].nunique()
            )


# --------------------
# WORKOUT LOG
# --------------------

elif page=="Workout Log":

    st.title("Workout Logger")

    exercise_type = st.selectbox(
        "Workout Type",
        [
            "Strength",
            "Bodyweight",
            "Running",
            "Walking",
            "Cycling"
        ]
    )

    exercise = st.text_input("Exercise")

    sets = 0
    reps = 0
    weight = 0
    distance = 0
    duration = 0

    goal = st.selectbox(
        "Fitness Goal",
        [
            "Fat Loss",
            "Muscle Gain",
            "Strength",
            "Athletic Performance"
        ]
    )

    if goal == "Fat Loss":

        st.info(
            "Recommended: 150+ mins cardio/week"
        )

    elif goal == "Muscle Gain":

        st.info(
            "Recommended: Progressive overload"
        )

    elif goal == "Strength":

        st.info(
            "Recommended: Heavy compound lifts"
        )

    else:

        st.info(
            "Recommended: Speed + Conditioning"
        )



    sets = 0
    reps = 0
    weight = 0
    distance = 0
    duration = 0

    if exercise_type in ["Strength","Bodyweight"]:

        sets = st.number_input(
            "Sets",
            1,
            20,
            3
        )

        reps = st.number_input(
            "Reps",
            1,
            100,
            10
        )

    if exercise_type == "Strength":

        weight = st.number_input(
            "Weight Used",
            0.0,
            500.0,
            20.0
        )

    if exercise_type in [
        "Running",
        "Walking",
        "Cycling"
    ]:

        distance = st.number_input(
            "Distance (km)",
            0.0,
            1000.0,
            5.0
        )

        duration = st.number_input(
            "Duration (minutes)",
            0,
            500,
            30
        )

    if st.button("Save Workout"):

        c.execute(
            """
            INSERT INTO workouts
            VALUES(?,?,?,?,?,?)
            """,
            (
                user_id,
                datetime.now().strftime("%Y-%m-%d"),
                exercise,
                sets,
                reps,
                weight
            )
        )

        conn.commit()

        st.success("Workout Saved")

    df = pd.read_sql_query(
        f"""
        SELECT * FROM workouts
        WHERE user_id={user_id}
        """,
        conn
    )

    st.dataframe(df)


# --------------------
# BMI CENTER
# --------------------
elif page=="BMI Center":

    st.title("🧬 BMI Center")

    profile = pd.read_sql_query(
        f"""
        SELECT *
        FROM profiles
        WHERE user_id={user_id}
        """,
        conn
    )

    if not profile.empty:

        p = profile.iloc[0]

        bmi_val = bmi(
            p["weight"],
            p["height"]
        )

        st.metric(
            "Current BMI",
            bmi_val
        )

        if bmi_val < 18.5:
            st.warning("Underweight")

        elif bmi_val < 25:
            st.success("Healthy")

        elif bmi_val < 30:
            st.warning("Overweight")

        else:
            st.error("Obese")
# --------------------
# PROGRESS
# --------------------

elif page=="Progress":

    st.title("📈 Progress Analytics")

    workouts = pd.read_sql_query(
        f"""
        SELECT *
        FROM workouts
        WHERE user_id={user_id}
        """,
        conn
    )

    weights = pd.read_sql_query(
        f"""
        SELECT *
        FROM weight_logs
        WHERE user_id={user_id}
        """,
        conn
    )

    if not weights.empty:

        fig = px.line(
            weights,
            x="date",
            y="weight",
            title="Weight Progress",
            markers=True
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            key="weight_chart"
        )

    if not workouts.empty:

        workouts["volume"] = (
            workouts["sets"]
            *
            workouts["reps"]
            *
            workouts["weight"]
        )

        workouts["week"] = (
            pd.to_datetime(
                workouts["date"]
            )
            .dt.to_period("W")
            .astype(str)
        )

        weekly = (
            workouts
            .groupby("week")["volume"]
            .sum()
            .reset_index()
        )

        fig4 = px.line(
            weekly,
            x="week",
            y="volume",
            markers=True,
            title="Weekly Volume Trend"
        )

        st.plotly_chart(
            fig4,
            use_container_width=True,
            key="weekly_volume"
        )
        
        if not workouts.empty:

          workout_days = len(
            workouts["date"].unique()
        )

        workout_dates = sorted(
            pd.to_datetime(
                workouts["date"]
            ).dt.date.unique(),
            reverse=True
        )

        streak = 0

        today = pd.Timestamp.today().date()

        if today not in workout_dates:
            today = (
                pd.Timestamp(today)
                -
                pd.Timedelta(days=1)
            ).date()

        current = today

        for d in workout_dates:

            if d == current:

                streak += 1

                current = (
                    pd.Timestamp(current)
                    -
                    pd.Timedelta(days=1)
                ).date()

            else:
                break

        first_day = pd.to_datetime(
            workouts["date"]
        ).min()

        total_days = (
            pd.Timestamp.today()
            -
            first_day
        ).days + 1

        consistency = round(
            workout_days /
            total_days * 100,
            1
        )

        total_volume = int(
            workouts["volume"].sum()
        )

        c1,c2,c3 = st.columns(3)

        c1.metric(
            "💪 Total Volume",
            f"{total_volume:,} kg"
        )

        c2.metric(
            "🔥 Consistency",
            f"{consistency}%"
        )

        c3.metric(
            "🏋 Workout Days",
            workout_days
        )

        st.subheader("🏆 Personal Records")

        prs = (
            workouts
            .groupby("exercise")["weight"]
            .max()
            .sort_values(
                ascending=False
            )
        )

        for ex,val in prs.items():

            est_1rm = round(
                val * (1 + 5/30),
                1
            )

            st.metric(
                f"{ex} 1RM",
                f"{est_1rm} kg"
            )

        workouts["week"] = (
            pd.to_datetime(
                workouts["date"]
            )
            .dt.to_period("W")
            .astype(str)
        )

        weekly = (
            workouts
            .groupby("week")["volume"]
            .sum()
            .reset_index()
        )

        fig4 = px.line(
            weekly,
            x="week",
            y="volume",
            title="Weekly Volume Trend",
            markers=True
        )

        st.plotly_chart(
            fig4,
            use_container_width=True,
            key="weekly_volume_chart"
        )

elif page=="Calendar":

    st.title("📅 Workout Calendar")

    workouts = pd.read_sql_query(
        f"""
        SELECT *
        FROM workouts
        WHERE user_id={user_id}
        """,
        conn
    )

    workout_dates = set(
        workouts["date"]
    ) if not workouts.empty else set()

    selected_date = st.date_input(
        "Choose Date"
    )

    if str(selected_date) in workout_dates:

        st.success(
            "Workout completed"
        )

        daily = workouts[
            workouts["date"]
            ==
            str(selected_date)
        ]

        st.dataframe(
            daily,
            use_container_width=True
        )

    else:

        st.error(
            "No workout logged"
        )

elif page=="Reminders":

    st.title("⏰ Workout Reminder")

    reminder_time = st.time_input(
        "Reminder Time"
    )

    if st.button("Save Reminder"):

        c.execute(
            "DELETE FROM reminders WHERE user_id=?",
            (user_id,)
        )

        c.execute(
            """
            INSERT INTO reminders
            VALUES(?,?)
            """,
            (
                user_id,
                str(reminder_time)
            )
        )

        conn.commit()

        st.success(
            "Reminder Saved"
        )
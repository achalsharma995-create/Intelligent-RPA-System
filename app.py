"""
Intelligent RPA System
A Streamlit-based Robotic Process Automation dashboard.

Run with:
    streamlit run app.py
"""

import time
import streamlit as st
import pandas as pd

from database import (
    init_db, log_job, get_all_jobs, get_metrics, clear_all_jobs, now_str,
    username_exists, create_user, get_user,
)
from auth import hash_password, verify_password, is_valid_username, is_valid_password
from cleaning_engine import read_uploaded_file, clean_dataframe, dataframe_to_bytes
from file_engine import (
    validate_folder, plan_organize_by_type, execute_organize_by_type,
    plan_batch_rename, execute_batch_rename,
)
from email_engine import PROVIDER_PRESETS, send_email, read_inbox, is_valid_email
from theme import inject_custom_css, hero_banner, page_header, app_footer

# ---------------------------------------------------------------------------
# Page & DB setup
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Intelligent RPA System",
    page_icon="🤖",
    layout="wide",
)

inject_custom_css()
init_db()

# ---------------------------------------------------------------------------
# Authentication gate
# ---------------------------------------------------------------------------
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
    st.session_state["username"] = None

if not st.session_state["logged_in"]:
    hero_banner(
        "🤖 Intelligent RPA System",
        "Automate repetitive office work and keep a transparent, auditable "
        "record of every run. Log in or create an account to get started.",
    )

    login_tab, signup_tab = st.tabs(["🔑 Login", "🆕 Sign Up"])

    with login_tab:
        with st.container(border=True):
            with st.form("login_form"):
                login_username = st.text_input("Username", key="login_username")
                login_password = st.text_input("Password", type="password", key="login_password")
                login_submitted = st.form_submit_button("Login", type="primary")

        if login_submitted:
            user = get_user(login_username.strip()) if login_username else None
            if user and verify_password(login_password, user["password_hash"], user["salt"]):
                st.session_state["logged_in"] = True
                st.session_state["username"] = user["username"]
                st.rerun()
            else:
                st.error("Invalid username or password.")

    with signup_tab:
        with st.container(border=True):
            with st.form("signup_form"):
                new_username = st.text_input("Choose a username", key="signup_username")
                new_password = st.text_input("Choose a password", type="password", key="signup_password")
                confirm_password = st.text_input("Confirm password", type="password", key="signup_confirm")
                signup_submitted = st.form_submit_button("Create Account", type="primary")

        if signup_submitted:
            uname = new_username.strip()
            if not is_valid_username(uname):
                st.error("Username must be 3–30 characters long.")
            elif not is_valid_password(new_password):
                st.error("Password must be at least 4 characters long.")
            elif new_password != confirm_password:
                st.error("Passwords do not match.")
            elif username_exists(uname):
                st.error("That username is already taken. Please choose another.")
            else:
                pw_hash, salt = hash_password(new_password)
                create_user(uname, pw_hash, salt)
                st.success("Account created! Please log in from the Login tab.")

    st.stop()

# From this point on, the user is authenticated.
current_user = st.session_state["username"]

# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------
st.sidebar.markdown(
    "<h2 style='margin-bottom:0;'>🤖 Intelligent RPA System</h2>"
    "<p style='margin-top:2px;'>Automate. Monitor. Trust the audit trail.</p>",
    unsafe_allow_html=True,
)
st.sidebar.success(f"👤 Logged in as **{current_user}**")

if st.sidebar.button("🚪 Logout"):
    st.session_state["logged_in"] = False
    st.session_state["username"] = None
    st.rerun()

page = st.sidebar.radio(
    "Navigate",
    ["📊 Dashboard", "🧹 Data Cleaning", "📁 File Automation", "📧 Email Automation",
     "📜 Job History", "ℹ️ About"],
)

st.sidebar.divider()
st.sidebar.markdown(
    "**Tech Stack**\n\n"
    "- Python\n- Streamlit\n- SQLite\n- Pandas\n- OpenPyXL"
)

# ---------------------------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------------------------
if page == "📊 Dashboard":
    page_header("📊 Automation Dashboard", f"Live metrics for {current_user}, pulled directly from the job audit database.")

    metrics = get_metrics(username=current_user)

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total Jobs", metrics["total_jobs"])
    col2.metric("Successful", metrics["successful_jobs"])
    col3.metric("Failed", metrics["failed_jobs"])
    col4.metric("Success Rate", f"{metrics['success_rate']}%")
    col5.metric("Avg. Time (s)", metrics["avg_execution_time"])

    st.divider()

    jobs_df = get_all_jobs(username=current_user)

    if jobs_df.empty:
        st.info("No jobs have been run yet. Head to **Data Cleaning** to run your first automation.")
    else:
        c1, c2 = st.columns(2)

        with c1:
            with st.container(border=True):
                st.subheader("Job Status Breakdown")
                status_counts = jobs_df["status"].value_counts()
                st.bar_chart(status_counts)

        with c2:
            with st.container(border=True):
                st.subheader("Execution Time by Job (seconds)")
                chart_df = jobs_df[["id", "execution_time"]].set_index("id").sort_index()
                st.line_chart(chart_df)

        st.subheader("Recent Jobs")
        with st.container(border=True):
            st.dataframe(
                jobs_df[["id", "task_name", "task_type", "status",
                         "start_time", "execution_time", "input_rows", "output_rows"]].head(10),
                use_container_width=True,
            )

# ---------------------------------------------------------------------------
# DATA CLEANING MODULE
# ---------------------------------------------------------------------------
elif page == "🧹 Data Cleaning":
    page_header("🧹 Excel / CSV Data Cleaning Automation", "Upload a file, choose your cleaning rules, and run the automation.")

    uploaded_file = st.file_uploader(
        "Upload a CSV or Excel file", type=["csv", "xlsx", "xls"]
    )

    if uploaded_file is not None:
        try:
            df, file_type = read_uploaded_file(uploaded_file)
        except Exception as e:
            st.error(f"Could not read file: {e}")
            df, file_type = None, None

        if df is not None:
            st.subheader("Preview (first 20 rows)")
            st.dataframe(df.head(20), use_container_width=True)
            st.caption(f"{len(df)} rows × {len(df.columns)} columns detected.")

            st.subheader("Cleaning Options")
            oc1, oc2, oc3 = st.columns(3)
            remove_dupes = oc1.checkbox("Remove duplicate rows", value=True)
            trim_ws = oc2.checkbox("Trim unnecessary spaces", value=True)
            remove_empty = oc3.checkbox("Remove empty rows", value=True)

            run = st.button("▶️ Run Automation", type="primary")

            if run:
                start = time.time()
                start_time = now_str()
                status = "Success"
                details = ""
                cleaned_df = None

                try:
                    cleaned_df, summary = clean_dataframe(
                        df,
                        remove_duplicates=remove_dupes,
                        trim_spaces=trim_ws,
                        remove_empty_rows=remove_empty,
                    )
                    details = (
                        f"Duplicates removed: {summary['duplicates_removed']}; "
                        f"Empty rows removed: {summary['empty_rows_removed']}; "
                        f"Cells trimmed: {summary['cells_trimmed']}"
                    )
                except Exception as e:
                    status = "Failed"
                    details = f"Error: {e}"

                end = time.time()
                execution_time = round(end - start, 4)
                end_time = now_str()

                log_job(
                    task_name=uploaded_file.name,
                    task_type="Data Cleaning",
                    status=status,
                    start_time=start_time,
                    end_time=end_time,
                    execution_time=execution_time,
                    input_rows=len(df),
                    output_rows=len(cleaned_df) if cleaned_df is not None else None,
                    details=details,
                    username=current_user,
                )

                if status == "Success":
                    st.success(
                        f"Automation completed in {execution_time}s — "
                        f"{summary['original_rows']} → {summary['final_rows']} rows."
                    )

                    m1, m2, m3 = st.columns(3)
                    m1.metric("Duplicates Removed", summary["duplicates_removed"])
                    m2.metric("Empty Rows Removed", summary["empty_rows_removed"])
                    m3.metric("Cells Trimmed", summary["cells_trimmed"])

                    st.subheader("Cleaned Data Preview")
                    st.dataframe(cleaned_df.head(20), use_container_width=True)

                    file_bytes, mime, out_name = dataframe_to_bytes(cleaned_df, file_type)
                    st.download_button(
                        "⬇️ Download Cleaned File",
                        data=file_bytes,
                        file_name=out_name,
                        mime=mime,
                        type="primary",
                    )
                else:
                    st.error(f"Automation failed: {details}")

    else:
        st.info("Upload a .csv or .xlsx file to get started.")

# ---------------------------------------------------------------------------
# FILE AUTOMATION MODULE
# ---------------------------------------------------------------------------
elif page == "📁 File Automation":
    page_header(
        "📁 File Automation",
        "Organize files into type-based folders, or batch-rename them. This acts on a "
        "real folder on this machine, so every action shows a preview first — "
        "nothing changes until you confirm.",
    )

    task_choice = st.selectbox(
        "Choose a task",
        ["Organize files by type", "Batch rename files"],
    )

    folder_path = st.text_input(
        "Folder path",
        placeholder=r"e.g. C:\Users\YourName\Downloads\test_folder",
    )

    st.divider()

    # ----------------------- Organize by type -----------------------
    if task_choice == "Organize files by type":
        st.subheader("Organize Files by Type")
        st.caption(
            "Files are grouped into subfolders such as Images, Documents, "
            "Spreadsheets, Code, Archives, and Others, based on extension."
        )

        if st.button("🔍 Preview Plan"):
            try:
                validate_folder(folder_path)
                plan = plan_organize_by_type(folder_path)
                st.session_state["organize_plan"] = plan
                if not plan:
                    st.info("No files found directly inside this folder.")
                else:
                    st.success(f"{len(plan)} file(s) found. Review the plan below, then run it.")
            except Exception as e:
                st.error(str(e))
                st.session_state.pop("organize_plan", None)

        plan = st.session_state.get("organize_plan")
        if plan:
            preview_df = pd.DataFrame(
                [{"File": p["file"], "Will move to folder": p["category"]} for p in plan]
            )
            st.dataframe(preview_df, use_container_width=True)

            if st.button("▶️ Run Automation", type="primary", key="run_organize"):
                start = time.time()
                start_time = now_str()
                status, details = "Success", ""
                try:
                    result = execute_organize_by_type(plan)
                    details = (
                        f"Moved: {result['moved']}, Skipped (already existed): "
                        f"{result['skipped']}, Errors: {len(result['errors'])}"
                    )
                    if result["errors"]:
                        details += f" | {'; '.join(result['errors'][:5])}"
                except Exception as e:
                    status, details, result = "Failed", f"Error: {e}", {"moved": 0}

                execution_time = round(time.time() - start, 4)
                log_job(
                    task_name=f"Organize: {folder_path}",
                    task_type="File Automation",
                    status=status,
                    start_time=start_time,
                    end_time=now_str(),
                    execution_time=execution_time,
                    input_rows=len(plan),
                    output_rows=result.get("moved", 0),
                    details=details,
                    username=current_user,
                )
                st.session_state.pop("organize_plan", None)

                if status == "Success":
                    st.success(f"Done in {execution_time}s — {details}")
                else:
                    st.error(details)

    # ----------------------- Batch rename -----------------------
    else:
        st.subheader("Batch Rename Files")

        c1, c2, c3 = st.columns(3)
        mode = c1.selectbox("Rename mode", ["sequential", "prefix", "suffix"])
        text = c2.text_input("Text to use", value="File" if mode == "sequential" else "")
        start_number = c3.number_input("Start number (sequential only)", min_value=1, value=1)

        if st.button("🔍 Preview Plan"):
            try:
                validate_folder(folder_path)
                if not text.strip():
                    raise ValueError("Please enter the text to use for renaming.")
                plan = plan_batch_rename(folder_path, mode, text.strip(), int(start_number))
                st.session_state["rename_plan"] = plan
                if not plan:
                    st.info("No files found directly inside this folder.")
                else:
                    st.success(f"{len(plan)} file(s) found. Review the plan below, then run it.")
            except Exception as e:
                st.error(str(e))
                st.session_state.pop("rename_plan", None)

        plan = st.session_state.get("rename_plan")
        if plan:
            preview_df = pd.DataFrame(
                [{"Current name": p["old_name"], "New name": p["new_name"]} for p in plan]
            )
            st.dataframe(preview_df, use_container_width=True)

            if st.button("▶️ Run Automation", type="primary", key="run_rename"):
                start = time.time()
                start_time = now_str()
                status, details = "Success", ""
                try:
                    result = execute_batch_rename(plan)
                    details = (
                        f"Renamed: {result['renamed']}, Skipped: {result['skipped']}, "
                        f"Errors: {len(result['errors'])}"
                    )
                    if result["errors"]:
                        details += f" | {'; '.join(result['errors'][:5])}"
                except Exception as e:
                    status, details, result = "Failed", f"Error: {e}", {"renamed": 0}

                execution_time = round(time.time() - start, 4)
                log_job(
                    task_name=f"Rename ({mode}): {folder_path}",
                    task_type="File Automation",
                    status=status,
                    start_time=start_time,
                    end_time=now_str(),
                    execution_time=execution_time,
                    input_rows=len(plan),
                    output_rows=result.get("renamed", 0),
                    details=details,
                    username=current_user,
                )
                st.session_state.pop("rename_plan", None)

                if status == "Success":
                    st.success(f"Done in {execution_time}s — {details}")
                else:
                    st.error(details)

# ---------------------------------------------------------------------------
# EMAIL AUTOMATION MODULE
# ---------------------------------------------------------------------------
elif page == "📧 Email Automation":
    page_header(
        "📧 Email Automation",
        "Send emails or check your inbox from here. Your email password is used "
        "only for this session — it is never saved to the database or disk.",
    )

    provider = st.selectbox("Email provider", list(PROVIDER_PRESETS.keys()))
    preset = PROVIDER_PRESETS[provider]
    st.info(f"ℹ️ {preset['note']}")

    ec1, ec2 = st.columns(2)
    with ec1:
        smtp_server = st.text_input("SMTP server", value=preset["smtp_server"])
        smtp_port = st.number_input("SMTP port", value=preset["smtp_port"] or 587, step=1)
    with ec2:
        imap_server = st.text_input("IMAP server", value=preset["imap_server"])

    ec3, ec4 = st.columns(2)
    your_email = ec3.text_input("Your email address")
    your_password = ec4.text_input(
        "App password", type="password",
        help="Use an App Password, not your regular login password, if your account has 2FA enabled.",
    )

    st.divider()

    send_tab, inbox_tab = st.tabs(["✉️ Send Email", "📥 Read Inbox"])

    # ----------------------- Send Email -----------------------
    with send_tab:
        to_email = st.text_input("To")
        subject = st.text_input("Subject")
        body = st.text_area("Message", height=150)

        if st.button("▶️ Send Email", type="primary"):
            start = time.time()
            start_time = now_str()
            status, details = "Success", ""

            try:
                if not your_email or not your_password:
                    raise ValueError("Please enter your email address and app password above.")
                send_email(
                    smtp_server, int(smtp_port), your_email, your_password,
                    to_email, subject, body,
                )
                details = f"Email sent to {to_email} with subject '{subject}'"
            except Exception as e:
                status = "Failed"
                details = f"Error: {e}"

            execution_time = round(time.time() - start, 4)
            log_job(
                task_name=f"Send Email to {to_email}",
                task_type="Email Automation",
                status=status,
                start_time=start_time,
                end_time=now_str(),
                execution_time=execution_time,
                input_rows=1,
                output_rows=1 if status == "Success" else 0,
                details=details,
                username=current_user,
            )

            if status == "Success":
                st.success(f"Email sent in {execution_time}s — {details}")
            else:
                st.error(details)

    # ----------------------- Read Inbox -----------------------
    with inbox_tab:
        num_emails = st.slider("Number of recent emails to fetch", 1, 25, 5)

        if st.button("▶️ Fetch Inbox", type="primary"):
            start = time.time()
            start_time = now_str()
            status, details = "Success", ""
            emails = []

            try:
                if not your_email or not your_password:
                    raise ValueError("Please enter your email address and app password above.")
                emails = read_inbox(imap_server, your_email, your_password, limit=num_emails)
                details = f"Fetched {len(emails)} email(s) from {your_email}"
            except Exception as e:
                status = "Failed"
                details = f"Error: {e}"

            execution_time = round(time.time() - start, 4)
            log_job(
                task_name=f"Read Inbox: {your_email}",
                task_type="Email Automation",
                status=status,
                start_time=start_time,
                end_time=now_str(),
                execution_time=execution_time,
                input_rows=num_emails,
                output_rows=len(emails),
                details=details,
                username=current_user,
            )

            if status == "Success":
                st.success(f"Done in {execution_time}s — {details}")
                for e in emails:
                    with st.container(border=True):
                        st.markdown(f"**{e['subject']}**")
                        st.caption(f"From: {e['from']} · {e['date']}")
                        st.write(e["snippet"])
            else:
                st.error(details)

# ---------------------------------------------------------------------------
# JOB HISTORY
# ---------------------------------------------------------------------------
elif page == "📜 Job History":
    page_header("📜 Job History & Audit Logs", f"Showing tasks run by {current_user} only.")

    jobs_df = get_all_jobs(username=current_user)

    if jobs_df.empty:
        st.info("No job history yet.")
    else:
        f1, f2 = st.columns([1, 3])
        status_filter = f1.selectbox("Filter by status", ["All", "Success", "Failed"])

        filtered = jobs_df if status_filter == "All" else jobs_df[jobs_df["status"] == status_filter]

        st.dataframe(filtered, use_container_width=True)

        csv_export = filtered.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Export Job History as CSV",
            data=csv_export,
            file_name="job_history.csv",
            mime="text/csv",
        )

        st.divider()
        with st.expander("⚠️ Clear My History"):
            st.warning("This permanently deletes your job records only (not other users').")
            if st.button("Delete My Job History"):
                clear_all_jobs(username=current_user)
                st.success("Your job history has been cleared.")
                st.rerun()

# ---------------------------------------------------------------------------
# ABOUT
# ---------------------------------------------------------------------------
else:
    page_header("ℹ️ About This Project")
    st.markdown(
        """
### Intelligent RPA System

A web-based Robotic Process Automation (RPA) platform built with **Python** and
**Streamlit**, designed to reduce manual, repetitive office work.

**Current capabilities (MCA Mini Project scope):**
- User accounts: sign up / log in, with each user's tasks kept fully separate
  (password stored as a salted PBKDF2 hash, never in plain text)
- Real Excel/CSV data-cleaning automation (duplicate removal, whitespace trimming,
  empty-row removal)
- Real file automation: organize files into type-based folders (Images, Documents,
  Spreadsheets, Code, Archives, etc.), and batch-rename files (prefix/suffix/sequential) —
  both with a mandatory preview step before anything is changed on disk
- Real email automation: send emails via SMTP and read recent inbox messages via IMAP
  (Gmail, Outlook, Yahoo presets included) — credentials are used only for the current
  session and are never written to the database or disk
- Persistent SQLite audit log of every automation run (status, execution time,
  input/output counts), tagged to the logged-in user
- Live dashboard with real per-user metrics: total jobs, success/failure counts,
  success rate, average execution time

**Planned extensions (MCA Major Project scope):**
- Browser automation (Selenium/Playwright)
- Natural-language task input → automation generation
- Job scheduling (cron-style recurring jobs)
- Advanced analytics dashboards
- Role-based access (admin vs regular user)
- AI-based workflow generation (LLM-assisted automation building)

**Objective:** To create a secure, user-friendly, and scalable platform that
automates repetitive office tasks and maintains transparent execution records.
        """
    )

app_footer()
